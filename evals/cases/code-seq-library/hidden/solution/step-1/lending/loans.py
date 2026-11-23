"""Loan periods and renewal limits."""

from datetime import timedelta

from .errors import ValidationError

LOAN_DAYS = {"book": 21, "audiobook": 21, "dvd": 7, "magazine": 7}
MAX_RENEWALS = 2


def due_date(kind, day):
    """The due date of an item of this kind lent on day."""
    try:
        days = LOAN_DAYS[kind]
    except KeyError:
        raise ValidationError(f"unknown kind: {kind!r}") from None
    return day + timedelta(days=days)
