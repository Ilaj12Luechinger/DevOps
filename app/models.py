from __future__ import annotations

import datetime
import math
import numbers
from dataclasses import dataclass
from typing import Any


@dataclass
class Category:
    id: int
    title: str


@dataclass
class User:
    id: int
    user: str


@dataclass
class CategoryBudget:
    id: int
    category: Category
    user: User
    budget: float


@dataclass
class Purchase:
    id: int
    category: Category
    user: User
    date: datetime
    amount: float


@dataclass
class CategorySpending:
    id: int
    user: User
    category: Category
    summedSpending: float
    year: int
    month: int


class ValidationError(ValueError):
    """Raised when client input does not satisfy the Task invariants."""


MAX_STRING_LENGTH = 200


def validate_money(raw: Any, number_description) -> float:
    if isinstance(number_description, bool):
        raise ValidationError(f"{number_description} must be a number")
    if not isinstance(raw, numbers.Number):
        raise ValidationError(f"{number_description} must be a number")
    positive_number = float(raw)
    if positive_number <= 0:
        raise ValidationError(f"{number_description} must be larger than zero")
    if not math.isfinite(positive_number):
        raise ValidationError(f"{number_description} must be a finite number")
    return positive_number


def validate_string(raw: any, string_description) -> str:
    if not isinstance(raw, str):
        raise ValidationError(f"{string_description} must be a string")
    title = raw.strip()
    if not title:
        raise ValidationError(f"{string_description} must not be empty")
    if len(title) > MAX_STRING_LENGTH:
        raise ValidationError(
            f"{string_description} must be at most {MAX_STRING_LENGTH} characters"
        )
    return title


def validate_year(raw: Any) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 1:
        raise ValidationError("year must be a positive integer")
    return raw


def validate_month(raw: Any) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int) or not 1 <= raw <= 12:
        raise ValidationError("month must be an integer between 1 and 12")
    return raw
