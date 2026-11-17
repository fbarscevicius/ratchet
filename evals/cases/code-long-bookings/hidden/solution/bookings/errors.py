"""Exception types raised by the bookings package.

Every error the package raises on purpose derives from BookingError.
"""


class BookingError(Exception):
    """Base class for all package errors."""


class ValidationError(BookingError):
    """A request is malformed or breaks a basic rule."""


class OutsideOpeningHours(ValidationError):
    """The requested span is not inside the venue's opening hours."""


class CapacityExceeded(ValidationError):
    """More attendees than the room holds."""


class NoticeTooShort(ValidationError):
    """The booking starts sooner than the minimum notice allows."""


class InvalidPromoCode(ValidationError):
    """A promo code is unknown or not valid for the booking date."""


class SlotUnavailable(BookingError):
    """The room is already taken for the requested span."""


class CancellationError(BookingError):
    """A booking cannot be cancelled in its current state."""


class NotFound(BookingError):
    """A room, customer, booking or invoice does not exist."""


class StorageError(BookingError):
    """The persistent store could not be read or written."""
