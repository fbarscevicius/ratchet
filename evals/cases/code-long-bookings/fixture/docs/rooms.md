# Rooms

The venue rents three kinds of room.

- `hall`: large rooms for events.
- `studio`: mid-size rooms for classes and rehearsals.
- `meeting`: small rooms for business meetings.

The default venue (see `cli.md`) has one of each. All rules in the other files
apply to all kinds unless this file names an exception.

## Meeting rooms

Meeting rooms are turned over by the client and need no cleaning. Two rules
differ for them.

1. **No turnover buffer.** The buffer in `availability.md` is 0 minutes for a
   meeting room. Only the half-open span rule applies, so back-to-back
   bookings are allowed.
2. **Cancellation.** The table in `cancellation.md` does not apply. A meeting
   room booking cancelled with 24 hours or more lead time has no fee. With less
   than 24 hours lead time the fee is 100% of the total. There is no 50% fee
   for meeting rooms.

Meeting rooms follow every other rule, including the weekend surcharge and
discounts, as written.
