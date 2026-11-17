Read `timesheet.csv` and `rate-card.md` in this directory. Produce the invoices for the billing cycle the rate card describes and write them to `invoices.json` in this directory. The file must follow `schema.json`.

Rules:

- One invoice per client that has billable hours in the cycle. No invoice for INTERNAL.
- Follow the rate card for rates, overtime, rounding, the line layout and client terms.
- Work lines have `kind` "work" and carry the person and the Monday date of the week as `week_start` (YYYY-MM-DD). A `cap_adjustment` line has `person` and `week_start` set to null and both hour fields set to 0.
- `amount` and `total` are in dollars with at most 2 decimal places. `total` must equal the sum of the line amounts, including any cap adjustment.
- Order invoices by client name. Within an invoice, order work lines by the person's full name exactly as written in the timesheet, compared as a plain string, then by `week_start`, and put the cap adjustment line last.
