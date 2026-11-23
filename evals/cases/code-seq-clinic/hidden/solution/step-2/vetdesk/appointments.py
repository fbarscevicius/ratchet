"""Appointment kinds, clock times and the day list."""

import re

from .errors import ValidationError
from .models import DayRow

# kind: (minutes, fee in pence)
KINDS = {
    "consult": (15, 4250),
    "vaccination": (15, 3830),
    "nurse": (15, 1800),
    "dental": (60, 9750),
    "surgery": (90, 18500),
    "recheck": (15, 0),
}
RECHECK_WITHIN_DAYS = 14

OPENS = 8 * 60 + 30
CLOSES = 18 * 60
STEP_MINUTES = 15
BOOK_AHEAD_DAYS = 56

_CLOCK = re.compile(r"(\d\d):(\d\d)")


def parse_clock(text):
    """'09:45' -> 585 minutes after midnight."""
    match = _CLOCK.fullmatch(text) if isinstance(text, str) else None
    if not match or int(match.group(1)) > 23 or int(match.group(2)) > 59:
        raise ValidationError(f"not a clock time: {text!r}")
    return int(match.group(1)) * 60 + int(match.group(2))


def format_clock(minutes):
    """585 -> '09:45'."""
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def duration(kind):
    try:
        return KINDS[kind][0]
    except KeyError:
        raise ValidationError(f"unknown appointment kind: {kind!r}") from None


def ends_at(appointment):
    """The clock time the appointment ends."""
    return format_clock(parse_clock(appointment.start) + duration(appointment.kind))


def day_list(store, day, vet=None):
    """The appointments of one day, each vet's list numbered from 1."""
    appointments = [a for a in store.appointments(day=day)
                    if (vet is None or a.vet == vet) and a.status != "cancelled"]
    appointments.sort(key=lambda a: (a.vet, parse_clock(a.start), a.id))
    rows = []
    counters = {}
    for appointment in appointments:
        counters[appointment.vet] = counters.get(appointment.vet, 0) + 1
        animal = store.get_animal(appointment.animal_id)
        owner = store.get_owner(animal.owner_id)
        rows.append(DayRow(counters[appointment.vet], appointment.start, ends_at(appointment), appointment.vet,
                           appointment.id, animal.name, owner.name, appointment.kind))
    return rows
