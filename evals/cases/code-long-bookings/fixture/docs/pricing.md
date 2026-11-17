# Pricing rules

A quote is built in this order. Each step uses the integers produced by the
step before.

1. **Billed time.** Time is billed in blocks of 30 minutes, rounded up. A span
   of 70 minutes is billed as 90 minutes. A span of exactly 90 minutes is billed
   as 90 minutes. `billed_minutes` is the result.
2. **Base price.** `base_minor` is the room's hourly rate times
   `billed_minutes`, divided by 60, rounded half up.
3. **Weekend surcharge.** When the local date of the booking start is a
   Saturday or a Sunday, `surcharge_minor` is 25% of `base_minor`, rounded half
   up. Public holidays count as weekend days for this rule, see `holidays.md`.
   The surcharge is added once, even when a day is both a weekend day and a
   holiday. Otherwise `surcharge_minor` is 0. `room_minor` is
   `base_minor + surcharge_minor`.
4. **Discount.** `discount_bp` and `discount_minor` come from `discounts.md`
   and are taken from `room_minor`.
5. **Extras.** Each extra costs a fixed price per unit, times its quantity.
   The extras are never surcharged and never discounted.

   | Extra | Price per unit |
   | --- | --- |
   | projector | 25.00 |
   | catering | 12.00 (a unit is one head) |
   | recording | 49.99 |

   `extras_minor` is the sum. `extra_lines` has one `(name, quantity, amount)`
   entry per extra, sorted by name. An unknown extra name, or a quantity that is
   not a positive integer, raises `ValidationError`.
6. **Net.** `net_minor = room_minor - discount_minor + extras_minor`.

Tax is not part of a quote. It is added on the invoice, see `invoicing.md`.
