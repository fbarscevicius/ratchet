"""BookingService ties the rules together."""

from . import availability, cancellation, invoicing, validation
from .errors import ValidationError
from .models import Booking, new_id
from .pricing import build_quote
from .timeutil import ensure_aware, local_date



class BookingService:
    """Quote, book, cancel and invoice. Time comes from the injected clock."""

    def __init__(self, venue, store, clock):
        self.venue = venue
        self.store = store
        self.clock = clock

    @property
    def offset(self):
        return self.venue.utc_offset_minutes

    def quote(self, room_id, start, end, tier="standard", extras=None, promo_code=None):
        room = self.venue.room(room_id)
        start, end = validation.validate_span(start, end)
        return build_quote(room, start, end, self.offset, tier, extras, promo_code)

    def is_available(self, room_id, start, end):
        room = self.venue.room(room_id)
        start, end = validation.validate_span(start, end)
        return availability.is_free(room, start, end, self.store.bookings_for_room(room_id))

    def find_free_slots(self, room_id, day, duration_minutes):
        room = self.venue.room(room_id)
        if isinstance(duration_minutes, bool) or not isinstance(duration_minutes, int) or duration_minutes < 1:
            raise ValidationError("duration must be a positive number of minutes")
        bookings = self.store.bookings_for_room(room_id)
        return availability.free_slots(room, day, duration_minutes, bookings, self.offset)

    def book(self, room_id, customer_id, start, end, attendees, extras=None, promo_code=None):
        room = self.venue.room(room_id)
        customer = self.store.get_customer(customer_id)
        start, end = validation.validate_span(start, end)
        validation.validate_duration(start, end)
        validation.validate_attendees(room, attendees)
        availability.check_opening_hours(start, end, self.offset)
        validation.check_notice(start, self.clock.now(), customer.tier)
        availability.assert_free(room, start, end, self.store.bookings_for_room(room_id))

        quote = build_quote(room, start, end, self.offset, customer.tier, extras, promo_code)
        now = self.clock.now()
        booking = Booking(
            id=new_id("B", self.store.next_sequence("booking")),
            room_id=room_id,
            customer_id=customer_id,
            start=start,
            end=end,
            attendees=attendees,
            created_at=now,
            extras={name: qty for name, qty, _ in quote.extra_lines},
            promo_code=promo_code,
        )
        invoice = self._issue_invoice(booking, quote, now)
        booking.invoice_number = invoice.number
        booking.total_minor = invoice.total_minor
        self.store.add_booking(booking)
        self.store.add_invoice(invoice)
        return booking

    def _issue_invoice(self, booking, quote, now):
        number = invoicing.format_invoice_number(local_date(now, self.offset).year, self.store.next_sequence("invoice"))
        return invoicing.build_invoice(number, booking.id, now, quote)

    def get_booking(self, booking_id):
        return self.store.get_booking(booking_id)

    def invoice_for(self, booking_id):
        return self.store.get_invoice(booking_id)

    def cancel(self, booking_id):
        booking = self.store.get_booking(booking_id)
        now = self.clock.now()
        cancellation.ensure_cancellable(booking, now)
        room = self.venue.room(booking.room_id)
        outcome = cancellation.settle(room, booking.total_minor, booking.start, now)
        booking.status = "cancelled"
        booking.cancelled_at = now
        booking.fee_minor = outcome.fee_minor
        booking.refund_minor = outcome.refund_minor
        self.store.update_booking(booking)
        return booking
