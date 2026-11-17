"""Venue configuration and tunable constants."""

from .models import Room, Venue

OPENING_MINUTE = 8 * 60
CLOSING_MINUTE = 22 * 60
MIN_DURATION_MINUTES = 60
MAX_DURATION_MINUTES = 12 * 60
SLOT_STEP_MINUTES = 30
BILLING_BLOCK_MINUTES = 30

BUFFER_MINUTES = 20
MIN_NOTICE_HOURS = 24
WEEKEND_SURCHARGE_BP = 2500
LONG_BOOKING_MINUTES = 360
LONG_BOOKING_BP = 1000
DISCOUNT_CAP_BP = 2000
VAT_BP = 2000

DEFAULT_VENUE = Venue(
    name="Marlow Hall Hire",
    utc_offset_minutes=60,
    rooms=(
        Room("hall", "Great Hall", 100, 12000, "hall"),
        Room("studio", "North Studio", 30, 6000, "studio"),
        Room("board", "Board Room", 12, 4000, "meeting"),
    ),
)


def find_room(room_id, venue=DEFAULT_VENUE):
    """Look a room up in a venue, DEFAULT_VENUE unless told otherwise."""
    return venue.room(room_id)
