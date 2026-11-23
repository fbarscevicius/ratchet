"""Clocks. The package never reads the system date directly."""

from datetime import date, timedelta


class Clock:
    """The real calendar."""

    def today(self):
        return date.today()


class FixedClock(Clock):
    """A clock that reports a set day until told otherwise."""

    def __init__(self, day):
        self._day = day

    def today(self):
        return self._day

    def set(self, day):
        self._day = day

    def advance(self, days=1):
        self._day = self._day + timedelta(days=days)
        return self._day
