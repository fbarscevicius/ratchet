# Invoicing

An invoice is issued when a booking is made, and stored with it. `invoice_for`
returns the stored invoice. `Booking.total_minor` equals the invoice's
`total_minor`, and `Booking.invoice_number` equals its `number`.

## Lines

In this order:

1. `Room hire`, amount `room_minor`.
2. `Discount`, amount `-discount_minor`, only when `discount_minor` is more than 0.
3. One line per extra in the order of `extra_lines`, description `Extra: <name>`,
   amount the extra's amount.

## Tax

VAT is 20%.

- Every line is taxable, except the `Extra: catering` line, which is zero-rated
  (`taxable=False`).
- `vat_minor` is 20% of the sum of the taxable line amounts (the discount line
  counts, as a negative amount), rounded half up. It is rounded once on the sum,
  never per line.
- `net_minor` is the sum of all lines. `total_minor = net_minor + vat_minor`.

## Numbering

`number` is `INV-<year>-<sequence>`. The sequence comes from the store counter
named `"invoice"` (`next_sequence`), so the first invoice of a store is 1. It is
written with at least 5 digits, padded with zeros: `INV-2026-00042`. The
counter does not restart in a new year. The year is the calendar year of
`issued_at` in venue local time. `issued_at` is the clock's moment at booking.

## Money format

`format_money(minor)` writes the amount with a comma between thousands and always
two decimals. A negative amount has a minus sign in front of the digits.

| Minor units | Text |
| --- | --- |
| 123456 | 1,234.56 |
| 5 | 0.05 |
| -5 | -0.05 |
| -123456 | -1,234.56 |
| 100000000 | 1,000,000.00 |
