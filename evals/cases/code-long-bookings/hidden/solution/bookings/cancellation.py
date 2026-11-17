"""Cancellation fees and refunds."""

from collections import namedtuple
from datetime import timedelta

from .errors import CancellationError
from .money import percent_bp

Outcome = namedtuple("Outcome", "fee_minor refund_minor")


def ensure_cancellable(booking, now):
    """Raise CancellationError if the booking cannot be cancelled now."""
    if booking.status == "cancelled":
        raise CancellationError("booking is already cancelled")
    if now >= booking.start:
        raise CancellationError("booking has already started")


def fee_percent(room, lead):
    """Percentage of the total kept as a fee when cancelling `lead` before start."""
    if room.kind == "meeting":
        return 0 if lead >= timedelta(hours=24) else 100
    if lead >= timedelta(hours=48):
        return 0
    if lead >= timedelta(hours=24):
        return 50
    return 100


def settle(room, total_minor, start, now):
    """Work out the fee and refund for cancelling at `now`."""
    pct = fee_percent(room, start - now)
    fee = percent_bp(total_minor, pct * 100)
    return Outcome(fee_minor=fee, refund_minor=total_minor - fee)
