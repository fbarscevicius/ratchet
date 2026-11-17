# ISS-01: back-to-back bookings are refused in meeting rooms

Status: open
Type: bug

Two meeting room bookings that touch (the first ends at 10:00, the second
starts at 10:00) are refused with `SlotUnavailable`. They should be accepted.
Meeting rooms have no turnover buffer, see `rooms.md`. A booking that overlaps
by even one minute is still refused.
