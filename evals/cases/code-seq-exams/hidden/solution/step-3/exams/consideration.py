"""Special consideration. See docs/consideration.md."""

from datetime import timedelta

from . import grading, series as series_mod
from .errors import NotFound, ValidationError
from .models import Consideration

REASONS = {
    "SC01": ("Terminal illness of the candidate", 5),
    "SC02": ("Death of a parent, brother, sister or child in the six months before the examination", 5),
    "SC03": ("Serious illness of the candidate at the time of the examination", 4),
    "SC04": ("Serious disturbance during the examination, such as an evacuation", 4),
    "SC05": ("Domestic crisis on the day of the examination", 3),
    "SC06": ("Accident or injury affecting the candidate's writing hand", 3),
    "SC07": ("Death of another close relative in the six months before the examination", 3),
    "SC08": ("Serious illness of a parent, brother or sister", 3),
    "SC09": ("Traumatic incident witnessed by the candidate in the month before the examination", 3),
    "SC10": ("Minor illness of the candidate on the day of the examination", 2),
    "SC11": ("Minor disturbance during the examination", 2),
    "SC12": ("Death of a more distant relative or a friend", 2),
    "SC13": ("Hay fever or asthma on the day of the examination", 1),
    "SC14": ("Noise outside the examination room", 1),
    "SC15": ("Court appearance of the candidate in the week before the examination", 1),
    "SC16": ("Wrong paper handed out and replaced during the session", 1),
}


def apply(store, today, entry, reason_code):
    try:
        _, percent = REASONS[reason_code]
    except (KeyError, TypeError):
        raise ValidationError(f"unknown reason {reason_code!r}") from None
    if entry.status == "withdrawn":
        raise ValidationError(f"entry {entry.id} is withdrawn")
    series = series_mod.series(entry.series_code)
    if not series.first_exam <= today <= series.results_on - timedelta(days=1):
        raise ValidationError(f"special consideration for {series.code} is not open on {today}")
    current = store.find_consideration(entry.id)
    if current is not None and current.percent >= percent:
        raise ValidationError(f"entry {entry.id} already has a consideration of {current.percent}%")
    granted = store.set_consideration(Consideration(entry.id, reason_code, percent, today))
    try:
        store.get_result(entry.id)
    except NotFound:
        return granted
    grading.grade(store, today, store.get_entry(entry.id))
    return granted
