import datetime
import threading
from collections.abc import Iterable
from typing import Protocol

from exceptions import ConflictError, NotFoundError
from models import (
    Category,
    CategoryBudget,
    CategorySpending,
    Purchase,
    User,
    ValidationError,
    validate_money,
    validate_string,
)


class BudgetRepository(Protocol):
    """Storage contract. Routes depend on this, never on a concrete backend."""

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
    def add_purchase(
        self, user_id: int, category_id: int, amount: float
    ) -> Purchase: ...
    def get_purchase(self, user_id: int, purchase_id: int) -> Purchase: ...
    def list_purchases(self, user_id: int) -> list[Purchase]: ...
    def list_category(self, user_id: int, category_id: int) -> list[Purchase]: ...
    def update_purchase(
        self, user_id: int, purchase_id: int, amount: float
    ) -> Purchase: ...
    def delete_purchase(self, purchase_id: int) -> bool: ...

    # reports
    def sum_categories(
        self, user_id: int, year: int, month: int
    ) -> list[CategorySpending]: ...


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
            raise NotFoundError(
                f"no budget for user {user_id} in category {category_id}"
            ) from None

    def _ensure_username_free(
        self, username: str, exclude_id: int | None = None
    ) -> None:
        wanted = username.casefold()
        for u in self._users.values():
            if u.id != exclude_id and u.user.casefold() == wanted:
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
            user = User(id=self._next_user_id, user=name)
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
            user.user = name  # purchases hold this object, so they see the change
            return user

    def delete_user(self, user_id: int) -> bool:
        """Deletes the user together with their purchases and budgets."""
        with self._lock:
            if self._users.pop(user_id, None) is None:
                return False
            self._purchases = {
                pid: p for pid, p in self._purchases.items() if p.user.id != user_id
            }
            self._budgets = {
                key: b for key, b in self._budgets.items() if key[0] != user_id
            }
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
                pid: p
                for pid, p in self._purchases.items()
                if p.category.id != category_id
            }
            self._budgets = {
                key: b for key, b in self._budgets.items() if key[1] != category_id
            }
            return True

    # ---- category budgets ----

    def add_category_budget(
        self, user_id: int, category_id: int, budget: float
    ) -> CategoryBudget:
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

    def update_purchase(
        self, user_id: int, purchase_id: int, amount: float
    ) -> Purchase:
        value = validate_money(amount, "amount")
        with self._lock:
            self._require_user(user_id)
            purchase = self._require_purchase(user_id, purchase_id)
            purchase.amount = value
            return purchase

    def delete_purchase(self, purchase_id: int) -> bool:
        with self._lock:
            return self._purchases.pop(purchase_id, None) is not None

    # ---- reports ----

    def sum_categories(
        self, user_id: int, year: int, month: int
    ) -> list[CategorySpending]:
        if isinstance(year, bool) or not isinstance(year, int) or year < 1:
            raise ValidationError("year must be a positive integer")
        if (
            isinstance(month, bool)
            or not isinstance(month, int)
            or not 1 <= month <= 12
        ):
            raise ValidationError("month must be an integer between 1 and 12")

        with self._lock:
            user = self._require_user(user_id)
            totals: dict[int, float] = {}
            for p in self._purchases.values():
                if (
                    p.user.id == user_id
                    and p.date.year == year
                    and p.date.month == month
                ):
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
