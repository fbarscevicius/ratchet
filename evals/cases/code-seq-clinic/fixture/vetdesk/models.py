"""Records held by the store."""

from dataclasses import dataclass
from datetime import date
from typing import Optional

SPECIES = ("dog", "cat", "rabbit")
STATUSES = ("booked", "arrived", "completed", "cancelled", "no_show")


@dataclass(frozen=True)
class Owner:
    id: str
    name: str
    phone: str
    email: Optional[str] = None


@dataclass(frozen=True)
class Animal:
    id: str
    name: str
    species: str
    born_on: date
    owner_id: str
    weight_g: Optional[int] = None


@dataclass
class Appointment:
    id: str
    animal_id: str
    vet: str
    day: date
    start: str
    kind: str
    status: str = "booked"


@dataclass(frozen=True)
class TreatmentLine:
    appointment_id: str
    code: str
    quantity: int = 1


@dataclass(frozen=True)
class DayRow:
    number: int
    start: str
    end: str
    vet: str
    appointment_id: str
    animal: str
    owner: str
    kind: str
