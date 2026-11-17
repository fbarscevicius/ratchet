# ISS-08: promo codes and combining discounts

Status: open
Type: feature

Marketing wants `SPRING15` limited to its season, unknown codes to be errors
instead of being ignored silently, and a discount for long bookings. When
a customer qualifies for several discounts they should all count. The rules are
in `discounts.md`; the log entries D-002 and D-005 change how they combine.
