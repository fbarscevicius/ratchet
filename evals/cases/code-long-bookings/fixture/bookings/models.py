"""Plain data types used across the package."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from .errors import NotFound

ROOM_KINDS = ("hall", "studio", "meeting")
TIERS = ("standard", "silver", "gold", "staff")


@dataclass(frozen=True)
class Room:
    id: str
    name: str
    capacity: int
    hourly_rate: int
    kind: str = "hall"


@dataclass(frozen=True)
class Venue:
    name: str
    utc_offset_minutes: int
    rooms: Tuple[Room, ...]

    def room(self, room_id):
        for room in self.rooms:
            if room.id == room_id:
                return room
        raise NotFound(f"no such room: {room_id}")


@dataclass(frozen=True)
class Customer:
    id: str
    name: str
    tier: str = "standard"


@dataclass
class Booking:
    id: str
    room_id: str
    customer_id: str
    start: datetime
    end: datetime
    attendees: int
    created_at: datetime
    extras: Dict[str, int] = field(default_factory=dict)
    promo_code: Optional[str] = None
    status: str = "confirmed"
    total_minor: int = 0
    invoice_number: Optional[str] = None
    cancelled_at: Optional[datetime] = None
    fee_minor: Optional[int] = None
    refund_minor: Optional[int] = None


@dataclass(frozen=True)
class InvoiceLine:
    description: str
    amount_minor: int
    taxable: bool = True


@dataclass
class Invoice:
    number: str
    booking_id: str
    issued_at: datetime
    lines: List[InvoiceLine]
    net_minor: int
    vat_minor: int
    total_minor: int


def new_id(prefix, number):
    """Build an identifier such as 'B-0007'."""
    return f"{prefix}-{number:04d}"


def is_active(booking):
    """A booking that still holds its room."""
    return booking.status == "confirmed"


def booking_hours(booking):
    """Length of a booking in hours, as a float. For display only."""
    return (booking.end - booking.start).total_seconds() / 3600


def describe_room(room):
    """One-line description of a room."""
    return f"{room.name} ({room.kind}, up to {room.capacity} people)"
