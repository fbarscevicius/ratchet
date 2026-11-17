# Discount rules

Discounts apply to `room_minor` only (hire plus weekend surcharge). They never
apply to extras. The discount amount is `room_minor * total_bp / 10000`, rounded
half up, taken once.

## Discount types

- **Tier.** Silver customers get 5% (500 bp). Gold customers get 10% (1000 bp).
  Standard and staff customers get nothing.
- **Promo code.** `SPRING15` gives 15% (1500 bp) on bookings whose local start
  date is between 2026-03-01 and 2026-05-31, both days included. Codes are
  matched ignoring case and surrounding spaces. A code that does not exist, or
  one used outside its dates, raises `InvalidPromoCode`.
- **Long booking.** A booking with 360 or more billed minutes gets 10%
  (1000 bp).

## Combining

When more than one discount applies, only the largest one is used. They do not
add up.
