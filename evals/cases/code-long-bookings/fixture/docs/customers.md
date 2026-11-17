# Customers

A customer has an id, a name and a tier.

| Tier | Meaning |
| --- | --- |
| standard | default, no discount |
| silver | 5% discount, see `discounts.md` |
| gold | 10% discount, see `discounts.md` |
| staff | venue employees booking for internal use |

## Staff

Staff bookings are exempt from the minimum notice rule in `availability.md`.
All other rules apply to them as to anyone else. They get no discount.
