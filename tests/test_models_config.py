import pytest

from app.config import Config
from app.exceptions import ValidationError
from app.models import (
    MAX_STRING_LENGTH,
    validate_money,
    validate_month,
    validate_string,
    validate_year,
)
from app.repository import InMemoryBudgetRepository, create_repository


@pytest.mark.parametrize("raw", [1, 0.01, 500])
def test_money_accepts_positive_numbers(raw):
    assert validate_money(raw, "amount") == float(raw)


@pytest.mark.parametrize("raw", [0, -1, "5", None, float("nan"), float("inf")])
def test_money_rejects_bad_values(raw):
    with pytest.raises(ValidationError):
        validate_money(raw, "amount")


def test_money_rejects_bool():
    with pytest.raises(ValidationError):
        validate_money(True, "amount")


def test_string_is_stripped_and_length_limit_is_inclusive():
    assert validate_string("  bob ", "name") == "bob"
    assert validate_string("x" * MAX_STRING_LENGTH, "name")


@pytest.mark.parametrize("raw", [None, 5, "", "   ", "x" * (MAX_STRING_LENGTH + 1)])
def test_string_rejects_bad_values(raw):
    with pytest.raises(ValidationError):
        validate_string(raw, "name")


def test_year_and_month_valid():
    assert validate_year(2026) == 2026
    assert validate_month(1) == 1
    assert validate_month(12) == 12


@pytest.mark.parametrize(
    "func,raw",
    [
        (validate_year, 0),
        (validate_year, True),
        (validate_year, "2026"),
        (validate_month, 0),
        (validate_month, 13),
        (validate_month, 1.5),
    ],
)
def test_year_and_month_invalid(func, raw):
    with pytest.raises(ValidationError):
        func(raw)


def test_config_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    monkeypatch.delenv("APP_VERSION", raising=False)
    config = Config.from_env()
    assert config.database_url is None
    assert config.log_level == "DEBUG"
    assert config.version == "0.0.0-dev"


def test_factory_defaults_to_memory():
    repo = create_repository(Config(None, "1", "INFO"))
    assert isinstance(repo, InMemoryBudgetRepository)
