"""Errors raised by the lending package."""


class LendingError(Exception):
    """Base of every package error."""


class ValidationError(LendingError):
    """Input that breaks a rule."""


class NotFound(LendingError):
    """An unknown key."""


class StorageError(LendingError):
    """A store file that cannot be read or written."""
