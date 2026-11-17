# ISS-03: odd prices are rounded to even

Status: open
Type: bug

A 90 minute booking in a room that costs 10.03 per hour is quoted at 15.04.
The exact price is 15.045, and halves round up (`docs/README.md` states the rule and `pricing.md`
applies it to the base price).
