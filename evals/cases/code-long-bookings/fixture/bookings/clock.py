"""Clocks. Services never read the system time directly, they ask a clock."""

from datetime import datetime, timedelta, timezone


class Clock:
    """Real clock, returns the current time in UTC."""

    def now(self):
        return datetime.now(timezone.utc)


class FixedClock(Clock):
    """A clock that only moves when told to. Used in tests."""

    def __init__(self, moment):
        self._moment = self._check(moment)

    @staticmethod
    def _check(moment):
        if moment.tzinfo is None or moment.utcoffset() is None:
            raise ValueError("clock time must be timezone-aware")
        return moment.astimezone(timezone.utc)

    def now(self):
        return self._moment

    def set(self, moment):
        self._moment = self._check(moment)

    def advance(self, **delta):
        """Move forward, for example advance(hours=2)."""
        self._moment = self._moment + timedelta(**delta)
