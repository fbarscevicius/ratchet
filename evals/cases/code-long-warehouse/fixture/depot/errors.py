"""Errors raised by the depot package. Every one derives from DepotError."""


class DepotError(Exception):
    """Base class of all package errors."""


class ValidationError(DepotError):
    """Input that breaks a rule: a bad quantity, unit, location or field."""


class ShortDated(ValidationError):
    """A perishable receipt with too little shelf life left."""


class NotFound(DepotError):
    """A product, lot, customer, order or invoice that does not exist."""


class InsufficientStock(DepotError):
    """An order that cannot be allocated as asked."""


class ReturnRefused(DepotError):
    """A return that the returns rules do not allow."""


class StorageError(DepotError):
    """A store file that cannot be read or written."""
