"""Errors raised by the raceday package."""


class RaceError(Exception):
    """Base of every package error."""


class ValidationError(RaceError):
    """Input that breaks a rule."""


class NotFound(RaceError):
    """An unknown key."""


class StorageError(RaceError):
    """A store file that cannot be read or written."""
