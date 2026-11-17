# Availability rules

## Opening hours

The venue is open from 08:00 to 22:00 local time. A booking must start at or
after 08:00 and end at or before 22:00, and must start and end on the same
local calendar date. A booking that ends at exactly 22:00 is fine. A booking
outside opening hours is rejected with `OutsideOpeningHours`.

## Time spans

A booking occupies the half-open span from `start` up to but not including
`end`. Two bookings where one ends at the minute the other starts do not
overlap.

## Turnover buffer

Between two confirmed bookings in the same room there must be a turnover
buffer of 30 minutes. A new booking clashes with an existing confirmed booking
in the same room when both of these hold:

- the new start is before the existing end plus the buffer, and
- the existing start is before the new end plus the buffer.

A clash raises `SlotUnavailable`. A cancelled booking never clashes with
anything. Bookings in different rooms never clash.

## Capacity

`attendees` must be a positive integer, and at most the room capacity.
Otherwise `ValidationError` (not positive) or `CapacityExceeded` (too many).

## Duration limits

`book` rejects a booking shorter than 60 minutes or longer than 12 hours with
`ValidationError`. These limits do not apply to `quote`.

## Minimum notice

`book` requires the booking to start at least 24 hours after the moment the
clock reports. A booking exactly 24 hours ahead is accepted. A shorter notice
raises the new `NoticeTooShort` error. `quote` does not check notice. Some
customers are exempt, see `customers.md`.

## Free slot search

`BookingService.find_free_slots(room_id, day, duration_minutes)` lists the
start times at which a booking of that length could be made on one local
calendar date `day` (a `datetime.date`).

- Candidate starts are on a 30 minute grid in local time: 08:00, 08:30, 09:00
  and so on.
- A candidate start is returned when a booking from that start for
  `duration_minutes` minutes passes the opening hours rule and does not clash
  under the buffer rule, exactly as `book` would judge it.
- The notice rule and the duration limits do not apply.
- The result is a list of timezone-aware UTC datetimes in ascending order. It
  is empty when no start fits.
- `duration_minutes` must be a positive integer, otherwise `ValidationError`.
