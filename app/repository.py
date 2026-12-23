import datetime
import logging
import threading
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import LiteralString, Protocol, cast

import psycopg
from psycopg import errors
from psycopg_pool import ConnectionPool

from app.config import Config
from app.exceptions import ConflictError, NotFoundError
from app.models import (
    Category,
    CategoryBudget,
    CategorySpending,
    Purchase,
    User,
    ValidationError,
    validate_money,
    validate_month,
    validate_string,
    validate_year,
)

log = logging.getLogger(__name__)

_PURCHASE_SELECT = """
    SELECT p.id, c.id, c.title, u.id, u.username, p.purchased_at, p.amount
    FROM purchases AS p
    JOIN categories AS c ON c.id = p.category_id
    JOIN users AS u ON u.id = p.user_id
    """

_BUDGET_SELECT = """
    SELECT b.id, c.id, c.title, u.id, u.username, b.budget
    FROM category_budgets AS b
    JOIN categories AS c ON c.id = b.category_id
    JOIN users AS u ON u.id = b.user_id
    """


class BudgetRepository(Protocol):
    """Storage contract. Routes depend on this, never on a concrete backend."""

    def healthy(self) -> bool: ...

    # users
    def add_user(self, username: str) -> User: ...
    def get_user(self, user_id: int) -> User: ...
    def list_users(self) -> list[User]: ...
    def update_user(self, user_id: int, username: str) -> User: ...
    def delete_user(self, user_id: int) -> bool: ...

    # categories
    def add_category(self, title: str) -> Category: ...
    def get_category(self, category_id: int) -> Category: ...
    def list_categories(self) -> list[Category]: ...
    def update_category(self, category_id: int, title: str) -> Category: ...
    def delete_category(self, category_id: int) -> bool: ...

    # category budgets (one per user and category)
    def add_category_budget(
        self, user_id: int, category_id: int, budget: float
    ) -> CategoryBudget: ...
    def get_category_budget(self, user_id: int, category_id: int) -> CategoryBudget: ...
    def list_category_budgets(self, user_id: int) -> list[CategoryBudget]: ...
    def update_category_budget(
        self, user_id: int, category_id: int, budget: float
    ) -> CategoryBudget: ...
    def delete_category_budget(self, user_id: int, category_id: int) -> bool: ...

    # purchases
    def add_purchase(self, user_id: int, category_id: int, amount: float) -> Purchase: ...
    def get_purchase(self, user_id: int, purchase_id: int) -> Purchase: ...
    def list_purchases(self, user_id: int) -> list[Purchase]: ...
    def list_category(self, user_id: int, category_id: int) -> list[Purchase]: ...
    def update_purchase(self, user_id: int, purchase_id: int, amount: float) -> Purchase: ...
    def delete_purchase(self, user_id: int, purchase_id: int) -> bool: ...

    # reports
    def sum_categories(self, user_id: int, year: int, month: int) -> list[CategorySpending]: ...


class InMemoryBudgetRepository:
    """Default backend. Data is lost when the process exits."""

    def __init__(
        self,
        users: Iterable[User] = (),
        categories: Iterable[Category] = (),
    ) -> None:
        self._users: dict[int, User] = {u.id: u for u in users}
        self._categories: dict[int, Category] = {c.id: c for c in categories}
        self._budgets: dict[tuple[int, int], CategoryBudget] = {}  # (user, category)
        self._purchases: dict[int, Purchase] = {}

        self._next_user_id = max(self._users, default=0) + 1
        self._next_category_id = max(self._categories, default=0) + 1
        self._next_budget_id = 1
        self._next_purchase_id = 1
        self._lock = threading.RLock()  # safe under threaded servers

    def healthy(self) -> bool:
        return True

    # ---- internal helpers ----

    def _require_user(self, user_id: int) -> User:
        try:
            return self._users[user_id]
        except KeyError:
            raise NotFoundError(f"user {user_id} not found") from None

    def _require_category(self, category_id: int) -> Category:
        try:
            return self._categories[category_id]
        except KeyError:
            raise NotFoundError(f"category {category_id} not found") from None

    def _require_purchase(self, user_id: int, purchase_id: int) -> Purchase:
        purchase = self._purchases.get(purchase_id)
        # Same error for "missing" and "someone else's" so IDs don't leak.
        if purchase is None or purchase.user.id != user_id:
            raise NotFoundError(f"purchase {purchase_id} not found")
        return purchase

    def _require_budget(self, user_id: int, category_id: int) -> CategoryBudget:
        try:
            return self._budgets[(user_id, category_id)]
        except KeyError:
            raise NotFoundError(f"no budget for user {user_id} in category {category_id}") from None

    def _ensure_username_free(self, username: str, exclude_id: int | None = None) -> None:
        wanted = username.casefold()
        for u in self._users.values():
            if u.id != exclude_id and u.username.casefold() == wanted:
                raise ConflictError(f"username '{username}' is already taken")

    def _ensure_title_free(self, title: str, exclude_id: int | None = None) -> None:
        wanted = title.casefold()
        for c in self._categories.values():
            if c.id != exclude_id and c.title.casefold() == wanted:
                raise ConflictError(f"category '{title}' already exists")

    # ---- users ----

    def add_user(self, username: str) -> User:
        name = validate_string(username, "username")
        with self._lock:
            self._ensure_username_free(name)
            user = User(id=self._next_user_id, username=name)
            self._users[user.id] = user
            self._next_user_id += 1
            return user

    def get_user(self, user_id: int) -> User:
        with self._lock:
            return self._require_user(user_id)

    def list_users(self) -> list[User]:
        with self._lock:
            return sorted(self._users.values(), key=lambda u: u.id)

    def update_user(self, user_id: int, username: str) -> User:
        name = validate_string(username, "username")
        with self._lock:
            user = self._require_user(user_id)
            self._ensure_username_free(name, exclude_id=user_id)
            user.username = name  # purchases hold this object, so they see the change
            return user

    def delete_user(self, user_id: int) -> bool:
        """Deletes the user together with their purchases and budgets."""
        with self._lock:
            if self._users.pop(user_id, None) is None:
                return False
            self._purchases = {pid: p for pid, p in self._purchases.items() if p.user.id != user_id}
            self._budgets = {key: b for key, b in self._budgets.items() if key[0] != user_id}
            return True

    # ---- categories ----

    def add_category(self, title: str) -> Category:
        clean = validate_string(title, "category title")
        with self._lock:
            self._ensure_title_free(clean)
            category = Category(id=self._next_category_id, title=clean)
            self._categories[category.id] = category
            self._next_category_id += 1
            return category

    def get_category(self, category_id: int) -> Category:
        with self._lock:
            return self._require_category(category_id)

    def list_categories(self) -> list[Category]:
        with self._lock:
            return sorted(self._categories.values(), key=lambda c: c.id)

    def update_category(self, category_id: int, title: str) -> Category:
        clean = validate_string(title, "category title")
        with self._lock:
            category = self._require_category(category_id)
            self._ensure_title_free(clean, exclude_id=category_id)
            category.title = clean
            return category

    def delete_category(self, category_id: int) -> bool:
        """Deletes the category together with its purchases and budgets."""
        with self._lock:
            if self._categories.pop(category_id, None) is None:
                return False
            self._purchases = {
                pid: p for pid, p in self._purchases.items() if p.category.id != category_id
            }
            self._budgets = {key: b for key, b in self._budgets.items() if key[1] != category_id}
            return True

    # ---- category budgets ----

    def add_category_budget(self, user_id: int, category_id: int, budget: float) -> CategoryBudget:
        value = validate_money(budget, "budget")
        with self._lock:
            user = self._require_user(user_id)
            category = self._require_category(category_id)
            if (user_id, category_id) in self._budgets:
                raise ConflictError(
                    f"user {user_id} already has a budget for category {category_id}"
                )
            entry = CategoryBudget(
                id=self._next_budget_id, category=category, user=user, budget=value
            )
            self._budgets[(user_id, category_id)] = entry
            self._next_budget_id += 1
            return entry

    def get_category_budget(self, user_id: int, category_id: int) -> CategoryBudget:
        with self._lock:
            self._require_user(user_id)
            self._require_category(category_id)
            return self._require_budget(user_id, category_id)

    def list_category_budgets(self, user_id: int) -> list[CategoryBudget]:
        with self._lock:
            self._require_user(user_id)
            return sorted(
                (b for (uid, _), b in self._budgets.items() if uid == user_id),
                key=lambda b: b.id,
            )

    def update_category_budget(
        self, user_id: int, category_id: int, budget: float
    ) -> CategoryBudget:
        value = validate_money(budget, "budget")
        with self._lock:
            self._require_user(user_id)
            self._require_category(category_id)
            entry = self._require_budget(user_id, category_id)
            entry.budget = value
            return entry

    def delete_category_budget(self, user_id: int, category_id: int) -> bool:
        with self._lock:
            self._require_user(user_id)
            self._require_category(category_id)
            return self._budgets.pop((user_id, category_id), None) is not None

    # ---- purchases ----

    def add_purchase(self, user_id: int, category_id: int, amount: float) -> Purchase:
        value = validate_money(amount, "amount")
        with self._lock:
            user = self._require_user(user_id)
            category = self._require_category(category_id)
            purchase = Purchase(
                id=self._next_purchase_id,
                category=category,
                user=user,
                date=datetime.datetime.now(),
                amount=value,
            )
            self._purchases[purchase.id] = purchase
            self._next_purchase_id += 1
            return purchase

    def get_purchase(self, user_id: int, purchase_id: int) -> Purchase:
        with self._lock:
            self._require_user(user_id)
            return self._require_purchase(user_id, purchase_id)

    def list_purchases(self, user_id: int) -> list[Purchase]:
        with self._lock:
            self._require_user(user_id)
            return sorted(
                (p for p in self._purchases.values() if p.user.id == user_id),
                key=lambda p: (p.date, p.id),
            )

    def list_category(self, user_id: int, category_id: int) -> list[Purchase]:
        with self._lock:
            self._require_user(user_id)
            self._require_category(category_id)
            return sorted(
                (
                    p
                    for p in self._purchases.values()
                    if p.user.id == user_id and p.category.id == category_id
                ),
                key=lambda p: (p.date, p.id),
            )

    def update_purchase(self, user_id: int, purchase_id: int, amount: float) -> Purchase:
        value = validate_money(amount, "amount")
        with self._lock:
            self._require_user(user_id)
            purchase = self._require_purchase(user_id, purchase_id)
            purchase.amount = value
            return purchase

    def delete_purchase(self, user_id: int, purchase_id: int) -> bool:
        with self._lock:
            purchase = self._purchases.get(purchase_id)
            if purchase is None or purchase.user.id != user_id:
                return False
            del self._purchases[purchase_id]
            return True

    # ---- reports ----

    def sum_categories(self, user_id: int, year: int, month: int) -> list[CategorySpending]:
        if isinstance(year, bool) or not isinstance(year, int) or year < 1:
            raise ValidationError("year must be a positive integer")
        if isinstance(month, bool) or not isinstance(month, int) or not 1 <= month <= 12:
            raise ValidationError("month must be an integer between 1 and 12")

        with self._lock:
            user = self._require_user(user_id)
            totals: dict[int, float] = {}
            for p in self._purchases.values():
                if p.user.id == user_id and p.date.year == year and p.date.month == month:
                    totals[p.category.id] = totals.get(p.category.id, 0.0) + p.amount

            return [
                CategorySpending(
                    id=category_id,  # one summary per category per user/month
                    user=user,
                    category=self._categories[category_id],
                    summedSpending=round(total, 2),
                    year=year,
                    month=month,
                )
                for category_id, total in sorted(totals.items())
            ]


class PostgresBudgetRepository:
    """Backend that accesses the postgres database"""

    def __init__(self, dsn: str) -> None:
        self._psycopg = psycopg
        self._pool = ConnectionPool(dsn, min_size=1, max_size=5, open=True)
        self._create_schema()

    def _create_schema(self) -> None:
        SQL_PATH = Path(__file__).resolve().parents[1] / "scripts" / "db-initialization.sql"
        sql = cast(LiteralString, SQL_PATH.read_text(encoding="utf-8"))
        with self._translate(), self._pool.connection() as conn:
            conn.execute(sql)

    def close(self) -> None:
        self._pool.close()

    def healthy(self) -> bool:
        try:
            with self._pool.connection(timeout=2) as conn:
                conn.execute("SELECT 1")
        except psycopg.Error:
            log.warning("database health check failed", exc_info=True)
            return False
        return True

    # ---- internal helpers ----

    @staticmethod
    @contextmanager
    def _translate(
        conflict: str = "already exists", missing: str = "referenced row not found"
    ) -> Iterator[None]:
        """Maps database errors to the repository's exceptions.

        Must wrap `self._pool.connection()` from the outside, so the rollback
        has happened before the error is translated.
        """
        try:
            yield
        except errors.UniqueViolation:
            raise ConflictError(conflict) from None
        except errors.ForeignKeyViolation:
            raise NotFoundError(missing) from None
        except errors.NumericValueOutOfRange:
            raise ValidationError("amount is too large") from None

    def _map_row_to_budget(self, row):
        id_, category_id, title, user_id, username, budget = row
        return CategoryBudget(
            id_, Category(category_id, title), User(user_id, username), float(budget)
        )

    def _map_row_to_purchase(self, row):
        id_, category_id, title, user_id, username, date, amount = row
        return Purchase(
            id_,
            Category(category_id, title),
            User(user_id, username),
            date,
            float(amount),
        )

    def _require_user(self, user_id: int) -> User:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT id, username FROM users WHERE id = %s", (user_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError(f"user {user_id} not found")
        return User(*row)

    def _require_category(self, category_id: int) -> Category:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT id, title FROM categories WHERE id = %s", (category_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError(f"category {category_id} not found")
        return Category(*row)

    def _require_purchase(self, user_id: int, purchase_id: int) -> Purchase:

        with self._pool.connection() as conn:
            row = conn.execute(
                _PURCHASE_SELECT + " WHERE p.id = %s AND p.user_id = %s",
                (purchase_id, user_id),
            ).fetchone()

        if row is None:
            raise NotFoundError(f"purchase {purchase_id} not found")

        return self._map_row_to_purchase(row)

    def _require_budget(self, user_id: int, category_id: int) -> CategoryBudget:

        with self._pool.connection() as conn:
            row = conn.execute(
                _BUDGET_SELECT + " WHERE b.user_id = %s AND b.category_id = %s",
                (user_id, category_id),
            ).fetchone()

        if row is None:
            raise NotFoundError(f"no budget for user {user_id} in category {category_id}")

        return self._map_row_to_budget(row)

    # ---- users ----

    def add_user(self, username: str) -> User:
        name = validate_string(username, "username")
        with (
            self._translate(conflict=f"username '{name}' is already taken"),
            self._pool.connection() as conn,
        ):
            row = conn.execute(
                "INSERT INTO users (username) VALUES (%s) RETURNING id, username",
                (name,),
            ).fetchone()
        return User(*row)

    def get_user(self, user_id: int) -> User:
        return self._require_user(user_id)

    def list_users(self) -> list[User]:
        with self._pool.connection() as conn:
            rows = conn.execute("SELECT id, username FROM users ORDER BY id").fetchall()
        return [User(*row) for row in rows]

    def update_user(self, user_id: int, username: str) -> User:
        name = validate_string(username, "username")
        with (
            self._translate(conflict=f"username '{name}' is already taken"),
            self._pool.connection() as conn,
        ):
            row = conn.execute(
                "UPDATE users SET username = %s WHERE id = %s RETURNING id, username",
                (name, user_id),
            ).fetchone()
        if row is None:
            raise NotFoundError(f"user {user_id} not found")
        return User(*row)

    def delete_user(self, user_id: int) -> bool:
        """Deletes the user together with their purchases and budgets (FK cascade)."""
        with self._pool.connection() as conn:
            return conn.execute("DELETE FROM users WHERE id = %s", (user_id,)).rowcount > 0

    # ---- categories ----

    def add_category(self, title: str) -> Category:
        clean = validate_string(title, "category title")
        with (
            self._translate(conflict=f"category '{clean}' already exists"),
            self._pool.connection() as conn,
        ):
            row = conn.execute(
                "INSERT INTO categories (title) VALUES (%s) RETURNING id, title",
                (clean,),
            ).fetchone()
        return Category(*row)

    def get_category(self, category_id: int) -> Category:
        return self._require_category(category_id)

    def list_categories(self) -> list[Category]:
        with self._pool.connection() as conn:
            rows = conn.execute("SELECT id, title FROM categories ORDER BY id").fetchall()
        return [Category(*row) for row in rows]

    def update_category(self, category_id: int, title: str) -> Category:
        clean = validate_string(title, "category title")
        with (
            self._translate(conflict=f"category '{clean}' already exists"),
            self._pool.connection() as conn,
        ):
            row = conn.execute(
                "UPDATE categories SET title = %s WHERE id = %s RETURNING id, title",
                (clean, category_id),
            ).fetchone()
        if row is None:
            raise NotFoundError(f"category {category_id} not found")
        return Category(*row)

    def delete_category(self, category_id: int) -> bool:
        """Deletes the category together with its purchases and budgets (FK cascade)."""
        with self._pool.connection() as conn:
            return conn.execute("DELETE FROM categories WHERE id = %s", (category_id,)).rowcount > 0

    # ---- category budgets ----

    def add_category_budget(self, user_id: int, category_id: int, budget: float) -> CategoryBudget:
        value = validate_money(budget, "budget")
        user = self._require_user(user_id)
        category = self._require_category(category_id)
        with (
            self._translate(
                conflict=f"user {user_id} already has a budget for category {category_id}",
                missing="user or category not found",
            ),
            self._pool.connection() as conn,
        ):
            row = conn.execute(
                "INSERT INTO category_budgets (user_id, category_id, budget) "
                "VALUES (%s, %s, %s) RETURNING id, budget",
                (user_id, category_id, value),
            ).fetchone()
        return CategoryBudget(row[0], category, user, float(row[1]))

    def get_category_budget(self, user_id: int, category_id: int) -> CategoryBudget:
        self._require_user(user_id)
        self._require_category(category_id)
        return self._require_budget(user_id, category_id)

    def list_category_budgets(self, user_id: int) -> list[CategoryBudget]:
        self._require_user(user_id)
        with self._pool.connection() as conn:
            rows = conn.execute(
                _BUDGET_SELECT + " WHERE b.user_id = %s ORDER BY b.id", (user_id,)
            ).fetchall()
        return [self._map_row_to_budget(row) for row in rows]

    def update_category_budget(
        self, user_id: int, category_id: int, budget: float
    ) -> CategoryBudget:
        value = validate_money(budget, "budget")
        self._require_user(user_id)
        self._require_category(category_id)
        existing = self._require_budget(user_id, category_id)
        with self._translate(), self._pool.connection() as conn:
            row = conn.execute(
                "UPDATE category_budgets SET budget = %s "
                "WHERE user_id = %s AND category_id = %s RETURNING budget",
                (value, user_id, category_id),
            ).fetchone()
        return replace(existing, budget=float(row[0]))

    def delete_category_budget(self, user_id: int, category_id: int) -> bool:
        self._require_user(user_id)
        self._require_category(category_id)
        with self._pool.connection() as conn:
            return (
                conn.execute(
                    "DELETE FROM category_budgets WHERE user_id = %s AND category_id = %s",
                    (user_id, category_id),
                ).rowcount
                > 0
            )

    # ---- purchases ----

    def add_purchase(self, user_id: int, category_id: int, amount: float) -> Purchase:
        value = validate_money(amount, "amount")
        date = datetime.datetime.now(datetime.UTC)
        user = self._require_user(user_id)
        category = self._require_category(category_id)
        with (
            self._translate(missing="user or category not found"),
            self._pool.connection() as conn,
        ):
            row = conn.execute(
                "INSERT INTO purchases (user_id, category_id, purchased_at, amount) "
                "VALUES (%s, %s, %s, %s) RETURNING id, amount",
                (user_id, category_id, date, value),
            ).fetchone()
        return Purchase(row[0], category, user, date, float(row[1]))

    def get_purchase(self, user_id: int, purchase_id: int) -> Purchase:
        self._require_user(user_id)
        return self._require_purchase(user_id, purchase_id)

    def list_purchases(self, user_id: int) -> list[Purchase]:
        self._require_user(user_id)
        with self._pool.connection() as conn:
            rows = conn.execute(
                _PURCHASE_SELECT + " WHERE p.user_id = %s ORDER BY p.purchased_at, p.id",
                (user_id,),
            ).fetchall()
        return [self._map_row_to_purchase(row) for row in rows]

    def list_category(self, user_id: int, category_id: int) -> list[Purchase]:
        self._require_user(user_id)
        self._require_category(category_id)
        with self._pool.connection() as conn:
            rows = conn.execute(
                _PURCHASE_SELECT + " WHERE p.user_id = %s AND p.category_id = %s"
                " ORDER BY p.purchased_at, p.id",
                (user_id, category_id),
            ).fetchall()
        return [self._map_row_to_purchase(row) for row in rows]

    def update_purchase(self, user_id: int, purchase_id: int, amount: float) -> Purchase:
        value = validate_money(amount, "amount")
        self._require_user(user_id)
        existing = self._require_purchase(user_id, purchase_id)
        with self._translate(), self._pool.connection() as conn:
            row = conn.execute(
                "UPDATE purchases SET amount = %s WHERE id = %s AND user_id = %s RETURNING amount",
                (value, purchase_id, user_id),
            ).fetchone()
        return replace(existing, amount=float(row[0]))

    def delete_purchase(self, user_id: int, purchase_id: int) -> bool:
        with self._pool.connection() as conn:
            return (
                conn.execute(
                    "DELETE FROM purchases WHERE id = %s AND user_id = %s",
                    (purchase_id, user_id),
                ).rowcount
                > 0
            )

    # ---- reports ----

    def sum_categories(self, user_id: int, year: int, month: int) -> list[CategorySpending]:
        year = validate_year(year)
        month = validate_month(month)
        user = self._require_user(user_id)
        # Month boundaries are computed in UTC, independent of session time zone.
        with self._pool.connection() as conn:
            rows = conn.execute(
                """
                WITH bounds AS (
                    SELECT make_timestamp(%(year)s, %(month)s, 1, 0, 0, 0) AS first_day
                )
                SELECT c.id, c.title, SUM(p.amount)
                FROM purchases AS p
                JOIN categories AS c ON c.id = p.category_id
                CROSS JOIN bounds AS b
                WHERE p.user_id = %(user_id)s
                  AND p.purchased_at >= b.first_day AT TIME ZONE 'UTC'
                  AND p.purchased_at < (b.first_day + interval '1 month') AT TIME ZONE 'UTC'
                GROUP BY c.id, c.title
                ORDER BY c.id
                """,
                {"year": year, "month": month, "user_id": user_id},
            ).fetchall()
        return [
            CategorySpending(
                category_id,  # one summary per category per user/month
                user,
                Category(category_id, title),
                round(float(total), 2),
                year,
                month,
            )
            for category_id, title, total in rows
        ]


def create_repository(config: Config) -> BudgetRepository:
    if config.database_url:
        log.info("using postgres repository")
        return PostgresBudgetRepository(config.database_url)

    log.warning(
        "no DATABASE_URL set, using in-memory repository: "
        "state is per-process and is lost on restart"
    )
    return InMemoryBudgetRepository()
