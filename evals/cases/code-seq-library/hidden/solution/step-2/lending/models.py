"""Records held by the store."""

from dataclasses import dataclass
from datetime import date
from typing import Optional

KINDS = ("book", "audiobook", "dvd", "magazine")


@dataclass(frozen=True)
class Branch:
    code: str
    name: str


@dataclass(frozen=True)
class Member:
    id: str
    name: str
    born_on: date
    home_branch: str


@dataclass(frozen=True)
class Item:
    barcode: str
    title: str
    kind: str
    branch: str
    price_pence: int


@dataclass
class Loan:
    id: str
    barcode: str
    member_id: str
    borrowed_on: date
    due_on: date
    returned_on: Optional[date] = None
    renewals: int = 0
    fine_pence: int = 0
    lost_on: Optional[date] = None
