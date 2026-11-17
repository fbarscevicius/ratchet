"""Availability: opening hours and room conflicts."""

from datetime import timedelta

from . import config
from .errors import OutsideOpeningHours, SlotUnavailable
from .timeutil import local_date, local_minutes, local_to_utc


def buffer_minutes(room):
    """Turnover time that must separate two bookings in a room."""
    return 0 if room.kind == "meeting" else config.BUFFER_MINUTES


def check_opening_hours(start, end, offset_minutes):
    """Raise OutsideOpeningHours unless the span is inside opening hours."""
    if local_date(start, offset_minutes) != local_date(end, offset_minutes):
        raise OutsideOpeningHours("a booking must finish on the day it starts")
    opens = local_minutes(start, offset_minutes)
    closes = local_minutes(end, offset_minutes)
    if opens < config.OPENING_MINUTE or closes > config.CLOSING_MINUTE:
        raise OutsideOpeningHours("outside opening hours")


def free_slots(room, day, duration_minutes, bookings, offset_minutes):
    """Start times on a local day where a booking of the given length would be accepted."""
    length = timedelta(minutes=duration_minutes)
    slots = []
    minute = config.OPENING_MINUTE
    while minute + duration_minutes <= config.CLOSING_MINUTE:
        start = local_to_utc(day, minute, offset_minutes)
        if is_free(room, start, start + length, bookings):
            slots.append(start)
        minute += config.SLOT_STEP_MINUTES
    return slots


def conflicts(room, start, end, bookings):
    """Confirmed bookings in `room` that clash with the span, buffer included."""
    gap = timedelta(minutes=buffer_minutes(room))
    clashing = []
    for other in bookings:
        if other.room_id != room.id or other.status == "cancelled":
            continue
        if start < other.end + gap and other.start < end + gap:
            clashing.append(other)
    return clashing


def is_free(room, start, end, bookings):
    return not conflicts(room, start, end, bookings)


def assert_free(room, start, end, bookings):
    if not is_free(room, start, end, bookings):
        raise SlotUnavailable(f"{room.name} is not available for that time")


def bookings_on_day(bookings, room_id, day, offset_minutes):
    """Confirmed bookings of a room that start on local date `day`, in time order."""
    found = [
        b
        for b in bookings
        if b.room_id == room_id and b.status != "cancelled" and local_date(b.start, offset_minutes) == day
    ]
    return sorted(found, key=lambda b: (b.start, b.id))


def next_conflict(room, start, end, bookings):
    """The earliest clashing booking, or None."""
    clashing = conflicts(room, start, end, bookings)
    if not clashing:
        return None
    return min(clashing, key=lambda b: (b.start, b.id))


def gaps(room, day, bookings, offset_minutes):
    """Free (start, end) UTC spans inside opening hours on a local day, ignoring buffers."""
    cursor = local_to_utc(day, config.OPENING_MINUTE, offset_minutes)
    closing = local_to_utc(day, config.CLOSING_MINUTE, offset_minutes)
    spans = []
    for booking in bookings_on_day(bookings, room.id, day, offset_minutes):
        if booking.start > cursor:
            spans.append((cursor, min(booking.start, closing)))
        cursor = max(cursor, booking.end)
    if cursor < closing:
        spans.append((cursor, closing))
    return spans
