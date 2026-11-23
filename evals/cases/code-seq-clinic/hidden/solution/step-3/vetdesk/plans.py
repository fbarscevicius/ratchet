"""The health plan, as docs/plans.md describes."""

from dataclasses import dataclass, replace
from datetime import date
from typing import Optional

from .errors import NotFound, ValidationError

# level: (monthly fee, species, covered appointment kinds, covered treatment codes, discount percent)
LEVELS = {
    "ESSENTIAL": (1250, ("dog", "cat", "rabbit"), ("vaccination",), (), 0),
    "COMPLETE": (1975, ("dog", "cat"), ("vaccination", "nurse"), ("CLAW",), 10),
}


@dataclass(frozen=True)
class Membership:
    animal_id: str
    level: str
    starts_on: date
    ends_on: Optional[date] = None


@dataclass(frozen=True)
class PlanFee:
    owner_id: str
    animal_id: str
    level: str
    amount_pence: int


def covers_kind(level, kind):
    return kind in LEVELS[level][2]


def covers_code(level, code):
    return code.startswith("VAC-") or code in LEVELS[level][3]


def discount_percent(level):
    return LEVELS[level][4]


def enrol(store, animal_id, level, starts_on):
    animal = store.get_animal(animal_id)
    if level not in LEVELS:
        raise ValidationError(f"unknown plan level: {level!r}")
    if animal.species not in LEVELS[level][1]:
        raise ValidationError(f"{level} is not open to a {animal.species}")
    for other in store.memberships(animal_id):
        if other.ends_on is None or other.ends_on >= starts_on:
            raise ValidationError(f"{animal_id} already has a membership")
    return store.add_membership(Membership(animal_id, level, starts_on))


def leave(store, animal_id, ends_on):
    store.get_animal(animal_id)
    current = [m for m in store.memberships(animal_id) if m.ends_on is None]
    if not current:
        raise NotFound(f"{animal_id} has no open membership")
    if ends_on < current[0].starts_on:
        raise ValidationError("a membership cannot end before it starts")
    return store.replace_membership(current[0], replace(current[0], ends_on=ends_on))


def _active(membership, day):
    return membership.starts_on <= day and (membership.ends_on is None or day <= membership.ends_on)


def membership_on(store, animal_id, day):
    store.get_animal(animal_id)
    return next((m for m in store.memberships(animal_id) if _active(m, day)), None)


def monthly_fees(store, year, month):
    first = date(year, month, 1)
    fees = []
    for membership in store.memberships():
        if _active(membership, first):
            animal = store.get_animal(membership.animal_id)
            fees.append(PlanFee(animal.owner_id, animal.id, membership.level, LEVELS[membership.level][0]))
    fees.sort(key=lambda f: (f.owner_id, f.animal_id))
    return fees
