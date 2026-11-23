"""Clocks. The board never reads the system date directly; it asks its clock."""

from datetime import date, timedelta


class Clock:
    """The real calendar."""

    def today(self):
        return date.today()


class FixedClock:
    """A clock that shows a set day until it is moved. Used by tests and scripts."""

    def __init__(self, day):
        if not isinstance(day, date):
            raise TypeError("FixedClock needs a datetime.date")
        self._day = day

    def today(self):
        return self._day

    def set(self, day):
        if not isinstance(day, date):
            raise TypeError("FixedClock needs a datetime.date")
        self._day = day

    def advance(self, days=1):
        self._day = self._day + timedelta(days=days)
        return self._day
