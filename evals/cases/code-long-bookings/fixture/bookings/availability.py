"""Availability: opening hours and room conflicts."""

from datetime import timedelta

from . import config
from .errors import OutsideOpeningHours, SlotUnavailable
from .timeutil import UTC


def buffer_minutes(room):
    """Turnover time that must separate two bookings in a room."""
    return config.BUFFER_MINUTES


def check_opening_hours(start, end, offset_minutes):
    """Raise OutsideOpeningHours unless the span is inside opening hours."""
    start_utc = start.astimezone(UTC)
    end_utc = end.astimezone(UTC)
    if start_utc.date() != end_utc.date():
        raise OutsideOpeningHours("a booking must finish on the day it starts")
    opens = start_utc.hour * 60 + start_utc.minute
    closes = end_utc.hour * 60 + end_utc.minute
    if opens < config.OPENING_MINUTE or closes > config.CLOSING_MINUTE:
        raise OutsideOpeningHours("outside opening hours")


def conflicts(room, start, end, bookings):
    """Confirmed bookings in `room` that clash with the span, buffer included."""
    gap = timedelta(minutes=buffer_minutes(room))
    clashing = []
    for other in bookings:
        if other.room_id != room.id or other.status == "cancelled":
            continue
        if start <= other.end + gap and other.start <= end + gap:
            clashing.append(other)
    return clashing


def is_free(room, start, end, bookings):
    return not conflicts(room, start, end, bookings)


def assert_free(room, start, end, bookings):
    if not is_free(room, start, end, bookings):
        raise SlotUnavailable(f"{room.name} is not available for that time")


def bookings_on_day(bookings, room_id, day, offset_minutes):
    """Confirmed bookings of a room that start on local date `day`, in time order."""
    from .timeutil import local_date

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
    from .timeutil import local_to_utc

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
