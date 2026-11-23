"""Vaccination due dates and reminders, as docs/reminders.md describes."""

import calendar
from dataclasses import dataclass
from datetime import date, timedelta

from .errors import ValidationError

# code: booster interval in months
VACCINES = {
    "VAC-DHP": 36,
    "VAC-L4": 12,
    "VAC-KC": 12,
    "VAC-FLU": 12,
    "VAC-RHD": 12,
    "VAC-RAB": 36,
}
WINDOW_BEFORE_DAYS = 14
WINDOW_AFTER_DAYS = 28
BOOKED_AHEAD_DAYS = 30


@dataclass(frozen=True)
class Reminder:
    animal_id: str
    owner_id: str
    code: str
    due_on: date


def add_months(day, months):
    years, month0 = divmod(day.month - 1 + months, 12)
    year, month = day.year + years, month0 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def due_date(store, animal_id, code):
    store.get_animal(animal_id)
    if code not in VACCINES:
        raise ValidationError(f"not a vaccine: {code!r}")
    given = [a.day for a in store.appointments(animal_id=animal_id) if a.status == "completed"
             and any(t.code == code for t in store.treatments(a.id))]
    return add_months(max(given), VACCINES[code]) if given else None


def _booked(store, animal_id, day):
    last = day + timedelta(days=BOOKED_AHEAD_DAYS)
    return any(a.kind == "vaccination" and a.status == "booked" and day <= a.day <= last
               for a in store.appointments(animal_id=animal_id))


def reminders(store, day):
    first = day - timedelta(days=WINDOW_BEFORE_DAYS)
    last = day + timedelta(days=WINDOW_AFTER_DAYS)
    found = []
    for animal in store.animals():
        if _booked(store, animal.id, day):
            continue
        for code in VACCINES:
            due = due_date(store, animal.id, code)
            if due is not None and first <= due <= last:
                found.append(Reminder(animal.id, animal.owner_id, code, due))
    found.sort(key=lambda r: (r.due_on, r.owner_id, r.animal_id, r.code))
    return found
