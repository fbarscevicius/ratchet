"""Clocks give the current calendar date. Tests inject FixedClock."""

from datetime import date, timedelta


class Clock:
    """The real calendar."""

    def today(self):
        return date.today()


class FixedClock(Clock):
    """A clock that stays on one date until it is moved."""

    def __init__(self, day):
        if not isinstance(day, date):
            raise TypeError("FixedClock needs a datetime.date")
        self._day = day

    def today(self):
        return self._day

    def set(self, day):
        self._day = day

    def advance(self, days=1):
        self._day = self._day + timedelta(days=days)
        return self._day


def days_between(first, second):
    """Calendar days from `first` to `second` (negative when second is earlier)."""
    return (second - first).days
