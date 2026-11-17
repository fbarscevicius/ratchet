# Cancellation

`BookingService.cancel(booking_id)` cancels on behalf of the customer. The
lead time is the booking's start minus the moment the clock reports.

## Fees

The total is the booking's `total_minor` (the invoice total, tax included).

| Lead time | Fee |
| --- | --- |
| 72 hours or more | none |
| 24 hours or more, less than 72 | 50% of the total |
| less than 24 hours | 100% of the total |

A lead time of exactly 72 hours is in the first row, exactly 24 hours in the
second. The fee is the percentage of the total rounded half up, and the refund
is the total minus the fee. So the two always add up to the total.

## Effects

`cancel` sets `status` to `"cancelled"`, `cancelled_at` to the clock's moment,
and `fee_minor` and `refund_minor` as above, saves the booking and returns it.
The cancelled booking no longer blocks its room.

## Errors

- A booking that is already cancelled: `CancellationError`.
- A booking whose start is at or before the clock's moment: `CancellationError`.
- An unknown booking id: `NotFound`.

Some room kinds have their own fee table, see `rooms.md`.
