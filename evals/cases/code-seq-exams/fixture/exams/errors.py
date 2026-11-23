"""Errors raised by the package. Every error is an ExamsError."""


class ExamsError(Exception):
    """Base of every error the package raises."""


class ValidationError(ExamsError):
    """A request breaks a rule of the documents."""


class EntryClosed(ValidationError):
    """An entry was made after entries for the series closed."""


class NotFound(ExamsError):
    """A record that was asked for does not exist."""


class StorageError(ExamsError):
    """A store file cannot be read or written."""
