"""Overdue fines."""

from .members import member_category
from .money import round_half_even

DAILY_RATE = {"book": 20, "audiobook": 20, "dvd": 100, "magazine": 10}
FINE_CAP = 800


def days_late(due_on, returned_on):
    """Days from the due date to the day of return, 0 when not late."""
    return max(0, (returned_on - due_on).days)


def overdue_fine(item, member, due_on, returned_on):
    """The fine in pence for an item due on due_on and returned on returned_on."""
    amount = days_late(due_on, returned_on) * DAILY_RATE[item.kind]
    category = member_category(member, returned_on)
    if category == "junior":
        amount = 0
    elif category == "senior":
        amount = round_half_even(amount, 2)
    return min(amount, FINE_CAP)
