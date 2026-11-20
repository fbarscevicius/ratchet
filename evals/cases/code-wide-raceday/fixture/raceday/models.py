"""Records held by the store."""

from dataclasses import dataclass
from datetime import date
from typing import Optional

SEXES = ("M", "F")
STATUSES = ("entered", "withdrawn", "finished", "dnf", "dq")


@dataclass(frozen=True)
class Club:
    code: str
    name: str
    affiliated: bool = True


@dataclass(frozen=True)
class Runner:
    id: str
    name: str
    born_on: date
    sex: str
    club: Optional[str] = None


@dataclass(frozen=True)
class Race:
    id: str
    name: str
    held_on: date
    distance_m: int
    fee_pence: int
    entry_closes: date


@dataclass
class Entry:
    race_id: str
    runner_id: str
    entered_on: date
    bib: Optional[int] = None
    status: str = "entered"
    seconds: Optional[int] = None
    penalty_seconds: int = 0


@dataclass(frozen=True)
class Placing:
    position: int
    runner_id: str
    bib: Optional[int]
    seconds: int
    category: str
    category_position: int
