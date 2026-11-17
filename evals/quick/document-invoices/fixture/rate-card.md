# Rate card and billing rules, October cycle

Maintained by Finance. If this page and an old email disagree, this page wins.

## Billing cycle

The October cycle covers four work weeks: Monday 2026-10-05 through Sunday
2026-11-01. A week always runs Monday to Sunday. Rows in the timesheet dated
outside the cycle belong to other invoices. Ignore them completely, they do not
count toward anything in this cycle, including overtime.

## Hourly rates (USD)

| Person           | Rate   | Notes                                       |
|------------------|--------|---------------------------------------------|
| Imogen Pryce     | 120.00 | Moves to 130.00 for weeks starting 2026-10-19 or later |
| Rafael Ontiveros | 95.00  |                                             |
| Sunita Karve     | 97.50  |                                             |
| Callum Reddy     | 88.25  |                                             |
| Wen Zhao         | 110.00 |                                             |
| Tomasz Lindqvist | 100.00 | Left in August, no hours expected           |

A person's rate is fixed for a whole week. The change for Imogen takes effect
on a Monday, so no week mixes the two rates.

The old 2025 rate table (Imogen 105.00, Rafael 85.00) is retired. Do not use it.

## Overtime

Overtime is hours above 40 for one person in one week, counting every row of
that person in that week across all clients. Overtime hours are billed at 1.5
times the person's rate for that week.

Count hours in date order within the week. When several rows share a date, take
them in the order they appear in the file. The file is not sorted: a few late
entries were appended at the bottom. The hours that take a person past 40 are
the overtime hours, and they are billed to whichever client the row belongs to.
A single row can be split, with part of its hours regular and part overtime.

Rows with billable = N (internal training, goodwill time) are not invoiced,
but their hours still count toward the person's 40 for the week.

## Invoice lines

One invoice per client. Each invoice has one work line per person per week
(Monday date as `week_start`) for that client's billable hours, showing
regular hours and overtime hours separately. Skip a person-week with no
billable hours for that client.

line amount = regular_hours x rate + overtime_hours x rate x 1.5

Compute the amount for the whole line, then round once to cents, halves up.

## Client terms

- Brightwell Dental has a monthly fee cap of 18,000.00 for the cycle. If the sum
  of that client's work lines is above the cap, add one more line of kind
  `cap_adjustment` with a negative amount that brings the invoice total down to
  exactly 18,000.00. If the sum is at or below the cap, no adjustment line.
- No other client has a cap. A rumour that Corvane Logistics has a 6,000.00
  cap is wrong, that deal never signed.
- INTERNAL is not a client and gets no invoice.
