"""Unit tests with a fake pool. They check Python logic, NOT the SQL itself."""

import datetime
from contextlib import contextmanager
from unittest.mock import MagicMock

import pytest
from psycopg import errors

from app import repository as module
from app.config import Config
from app.exceptions import ConflictError, NotFoundError, ValidationError

NOW = datetime.datetime(2026, 1, 15, tzinfo=datetime.UTC)
USER = (1, "alice")
CATEGORY = (2, "food")
BUDGET = (3, 2, "food", 1, "alice", 100)
PURCHASE = (4, 2, "food", 1, "alice", NOW, 9.5)


class FakePool:
    """Each execute() consumes the next queued result (or raises it)."""

    def __init__(self):
        self.results = []
        self.closed = False

    @contextmanager
    def connection(self, timeout=None):
        conn = MagicMock()
        conn.execute.side_effect = self._execute
        yield conn

    def _execute(self, *args):
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        cursor = MagicMock()
        if isinstance(result, int):
            cursor.rowcount = result
        cursor.fetchone.return_value = result
        cursor.fetchall.return_value = result
        return cursor

    def close(self):
        self.closed = True


@pytest.fixture
def pool(monkeypatch):
    fake = FakePool()
    fake.results = [None]  # schema creation
    monkeypatch.setattr(module, "ConnectionPool", lambda *a, **k: fake)
    monkeypatch.setattr(module.Path, "read_text", lambda *a, **k: "SELECT 1")
    return fake


@pytest.fixture
def pg(pool):
    return module.create_repository(Config("postgresql://fake", "1", "INFO"))


def test_users(pg, pool):
    pool.results = [USER, USER, [USER], USER, 1, 0]
    assert pg.add_user("alice").id == 1
    assert pg.get_user(1).username == "alice"
    assert len(pg.list_users()) == 1
    assert pg.update_user(1, "alice").id == 1
    assert pg.delete_user(1) is True
    assert pg.delete_user(1) is False
    pg.close()
    assert pool.closed


def test_categories(pg, pool):
    pool.results = [CATEGORY, CATEGORY, [CATEGORY], CATEGORY, 1]
    assert pg.add_category("food").id == 2
    assert pg.get_category(2).title == "food"
    assert len(pg.list_categories()) == 1
    assert pg.update_category(2, "food").id == 2
    assert pg.delete_category(2)


def test_budgets(pg, pool):
    pool.results = [USER, CATEGORY, (3, 100)]
    assert pg.add_category_budget(1, 2, 100).budget == 100
    pool.results = [USER, CATEGORY, BUDGET]
    assert pg.get_category_budget(1, 2).id == 3
    pool.results = [USER, [BUDGET]]
    assert len(pg.list_category_budgets(1)) == 1
    pool.results = [USER, CATEGORY, BUDGET, (50,)]
    assert pg.update_category_budget(1, 2, 50).budget == 50
    pool.results = [USER, CATEGORY, 1]
    assert pg.delete_category_budget(1, 2)


def test_purchases(pg, pool):
    pool.results = [USER, CATEGORY, (4, 9.5)]
    assert pg.add_purchase(1, 2, 9.5).amount == 9.5
    pool.results = [USER, PURCHASE]
    assert pg.get_purchase(1, 4).id == 4
    pool.results = [USER, [PURCHASE]]
    assert len(pg.list_purchases(1)) == 1
    pool.results = [USER, CATEGORY, [PURCHASE]]
    assert len(pg.list_category(1, 2)) == 1
    pool.results = [USER, PURCHASE, (7,)]
    assert pg.update_purchase(1, 4, 7).amount == 7
    pool.results = [1]
    assert pg.delete_purchase(1, 4)


def test_report(pg, pool):
    pool.results = [USER, [(2, "food", 10.306)]]
    assert pg.sum_categories(1, 2026, 1)[0].summedSpending == 10.31


@pytest.mark.parametrize(
    "call",
    [
        lambda r: r.get_user(9),
        lambda r: r.get_category(9),
        lambda r: r.update_user(9, "x"),
        lambda r: r.update_category(9, "x"),
    ],
)
def test_missing_rows(pg, pool, call):
    pool.results = [None]
    with pytest.raises(NotFoundError):
        call(pg)


@pytest.mark.parametrize(
    "db_error,expected",
    [
        (errors.UniqueViolation, ConflictError),
        (errors.ForeignKeyViolation, NotFoundError),
        (errors.NumericValueOutOfRange, ValidationError),
    ],
)
def test_database_errors_are_translated(pg, pool, db_error, expected):
    pool.results = [db_error()]
    with pytest.raises(expected):
        pg.add_user("alice")


def test_update_missing_budget(pg, pool):
    pool.results = [USER, CATEGORY, None, None]
    with pytest.raises(NotFoundError):
        pg.update_category_budget(1, 2, 5)


def test_update_missing_purchase(pg, pool):
    pool.results = [USER, None, None]
    with pytest.raises(NotFoundError):
        pg.update_purchase(1, 99, 5)


@pytest.mark.parametrize("result,expected", [((1,), True), (errors.OperationalError(), False)])
def test_healthy(pg, pool, result, expected):
    pool.results = [result]
    assert pg.healthy() is expected
