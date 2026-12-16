from __future__ import annotations

import datetime
import numbers
from dataclasses import dataclass
from typing import Any


@dataclass
class Category:
    id: int
    title: str
    budget: float


@dataclass
class Purchases:
    id: int
    category_fk: int
    date: datetime
    amount: float


class ValidationError(ValueError):
    """Raised when client input does not satisfy the Task invariants."""


MAX_TITLE_LENGTH = 200


def validate_positive_number(raw: Any, number_description) -> float:
    if not isinstance(raw, numbers.Number):
        raise ValidationError(f"{number_description} must be a number")
    positive_number = float(raw)
    if positive_number <= 0:
        raise ValidationError(f"{number_description} must be larger than zero")
    return positive_number


def validate_title(raw: any) -> str:
    if not isinstance(raw, str):
        raise ValidationError("title must be a string")
    title = raw.strip()
    if not title:
        raise ValidationError("title must not be empty")
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError(f"title must be at most {MAX_TITLE_LENGTH} characters")
    return title
