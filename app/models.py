from __future__ import annotations

import datetime
from dataclasses import dataclass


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
