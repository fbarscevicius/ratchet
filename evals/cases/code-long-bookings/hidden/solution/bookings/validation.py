"""Request validation. Each function raises a ValidationError subclass."""

from datetime import timedelta

from . import config
from .errors import CapacityExceeded, NoticeTooShort, ValidationError
from .timeutil import ensure_aware


def validate_span(start, end):
    """Return (start, end) in UTC, checking both are aware and ordered."""
    start = ensure_aware(start, "start")
    end = ensure_aware(end, "end")
    if end <= start:
        raise ValidationError("end must be after start")
    return start, end


def validate_duration(start, end):
    length = end - start
    if length < timedelta(minutes=config.MIN_DURATION_MINUTES):
        raise ValidationError("booking is shorter than the minimum duration")
    if length > timedelta(minutes=config.MAX_DURATION_MINUTES):
        raise ValidationError("booking is longer than the maximum duration")


def check_notice(start, now, tier):
    """Raise NoticeTooShort when a non-staff booking starts too soon."""
    if tier == "staff":
        return
    if start - now < timedelta(hours=config.MIN_NOTICE_HOURS):
        raise NoticeTooShort("bookings need 24 hours notice")


def validate_attendees(room, attendees):
    if isinstance(attendees, bool) or not isinstance(attendees, int) or attendees < 1:
        raise ValidationError("attendees must be a positive integer")
    if attendees > room.capacity:
        raise CapacityExceeded(f"{room.name} holds {room.capacity} people")


def validate_customer_fields(customer_id, name, tier):
    """Check the fields of a new customer record."""
    from .models import TIERS

    if not isinstance(customer_id, str) or not customer_id.strip():
        raise ValidationError("customer id must be a non-empty string")
    if not isinstance(name, str) or not name.strip():
        raise ValidationError("customer name must be a non-empty string")
    if tier not in TIERS:
        raise ValidationError(f"unknown tier: {tier}")


def validate_promo_format(code):
    """Promo codes are short alphanumeric strings."""
    cleaned = code.strip()
    if not cleaned or len(cleaned) > 20 or not cleaned.isalnum():
        raise ValidationError("promo codes are 1 to 20 letters or digits")
    return cleaned


def validate_day_range(first, last):
    if last < first:
        raise ValidationError("last day is before first day")
    if (last - first).days > 366:
        raise ValidationError("range is longer than a year")


def validate_venue(venue):
    """Sanity checks for a venue definition."""
    seen = set()
    for room in venue.rooms:
        if room.id in seen:
            raise ValidationError(f"duplicate room id: {room.id}")
        seen.add(room.id)
        if room.capacity < 1:
            raise ValidationError(f"room capacity must be positive: {room.id}")
        if room.hourly_rate < 0:
            raise ValidationError(f"room rate must not be negative: {room.id}")
    if not -14 * 60 <= venue.utc_offset_minutes <= 14 * 60:
        raise ValidationError("utc offset out of range")
