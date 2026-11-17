# Public API

Everything listed here is public. Names, argument order, argument names and
return types stay as they are. New behaviour may add names; it may not rename
or remove these.

## bookings.errors

`BookingError(Exception)` is the base of all package errors. Subclasses of
`BookingError`: `ValidationError`, `SlotUnavailable`, `CancellationError`,
`NotFound`, `StorageError`. Subclasses of `ValidationError`: `OutsideOpeningHours`,
`CapacityExceeded`, `InvalidPromoCode`, and the new `NoticeTooShort`
(see `availability.md`).

## bookings.models

- `Room(id, name, capacity, hourly_rate, kind="hall")`, frozen. Kinds: `hall`, `studio`, `meeting`.
- `Venue(name, utc_offset_minutes, rooms)`, frozen. `Venue.room(room_id)` returns a room or raises `NotFound`.
- `Customer(id, name, tier="standard")`, frozen. Tiers: `standard`, `silver`, `gold`, `staff`.
- `Booking`: fields `id, room_id, customer_id, start, end, attendees, created_at,
  extras, promo_code, status, total_minor, invoice_number, cancelled_at,
  fee_minor, refund_minor`. `status` is `"confirmed"` or `"cancelled"`.
- `InvoiceLine(description, amount_minor, taxable=True)`, frozen.
- `Invoice`: fields `number, booking_id, issued_at, lines, net_minor, vat_minor, total_minor`.

## bookings.clock

`Clock().now()`, and `FixedClock(moment)` with `now()`, `set(moment)`, `advance(**delta)`.

## bookings.service

`BookingService(venue, store, clock)` with:

- `quote(room_id, start, end, tier="standard", extras=None, promo_code=None) -> Quote`
- `is_available(room_id, start, end) -> bool`
- `book(room_id, customer_id, start, end, attendees, extras=None, promo_code=None) -> Booking`
- `cancel(booking_id) -> Booking` (the updated booking)
- `invoice_for(booking_id) -> Invoice`
- `get_booking(booking_id) -> Booking`
- `find_free_slots(room_id, day, duration_minutes) -> list[datetime]` (new, see `availability.md`)

`start` and `end` are timezone-aware datetimes. `extras` maps an extra's name to a
positive integer quantity.

## bookings.pricing

`Quote` (frozen) with fields `room_id, billed_minutes, base_minor, surcharge_minor,
room_minor, discount_bp, discount_minor, extras_minor, net_minor, extra_lines`.
`discount_bp` is the total discount in basis points (1% = 100 bp).
`extra_lines` is a tuple of `(name, quantity, amount_minor)`.

## bookings.storage

`InMemoryStore()` and `JsonStore(path)` with `add_customer, get_customer,
add_booking, update_booking, get_booking, all_bookings, bookings_for_room,
add_invoice, get_invoice, next_sequence(name)`. `next_sequence` returns 1, 2, 3
and so on for each call with the same name.

## bookings.money

`div_half_up(numerator, denominator)`, `percent_bp(amount, basis_points)`,
`format_money(minor)`, `parse_money(text)`.

## bookings.timeutil

`parse_iso(text, offset_minutes=0)`, `local_date(moment, offset_minutes)`,
`to_local(moment, offset_minutes)`.

## bookings.config

`DEFAULT_VENUE` (see `cli.md` for its rooms).

## bookings.cli

`main(argv=None, out=None, err=None) -> int`. `out` and `err` are text streams.
