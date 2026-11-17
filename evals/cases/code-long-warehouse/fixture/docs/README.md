# Quarry Lane warehouse library: documentation

The `depot` package runs stock, orders, allocation, picking, invoicing and
returns for the Fenwold Trading Co. distribution centre at Quarry Lane. Fenwold
sells groceries and catering supplies to cafes, canteens and caterers.

Files in this directory:

- `api.md`: public names, signatures and fields.
- `catalog.md`: what a product record holds.
- `units.md`: units of measure and pack sizes.
- `stock.md`: lots, locations, receiving, stock levels, stock counts and
  replenishment.
- `allocation.md`: allocating orders to lots, short stock, shipping and the
  pick list.
- `pricing.md`: line prices, discounts, order totals and the small order charge.
- `tax.md`: tax classes and how tax is worked out.
- `returns.md`: returns and credit notes.
- `customers.md`: customer account settings.
- `cli.md`: the command line tool.
- `decisions.md`: the decision log.

The issue tracker is the `issues/` directory at the top of the repository, one
file per issue.

## How to read these files together

1. The rule files (every file listed above except `decisions.md`) describe the
   system as it was agreed in January 2026. `decisions.md` records the decisions
   taken since then. Where a decision and a rule file differ, the decision wins.
   Where two decisions cover the same rule, the decision with the higher number
   wins.
2. A rule in one file and an exception to it in another file both apply. The
   exception covers only the cases it names; everything else follows the rule.
3. An issue with status `open` is work to do. An issue with status `wontfix` or
   `superseded` must not be implemented, in any form. Its file says why.
4. Behaviour that no document and no open issue describes stays as it is.

## Conventions

- Money is an integer number of cents. Amounts are written with two decimals,
  so `150.00` in a document means 15000 cents.
- Percentages are held in basis points: 1% is 100 bp, 2.5% is 250 bp. Whenever
  a percentage of an amount is taken, the result is rounded to a whole cent
  once, at the step the rule names. An exact half cent goes to the even cent:
  12.5 becomes 12, 13.5 becomes 14, -12.5 becomes -12. Any other share of an
  amount that a rule asks for (for example a part of a line) is rounded the
  same way. `depot.money.round_half_even` and `depot.money.percent_bp` do this.
- Stock quantities are whole numbers of eaches, see `units.md`.
- Dates are calendar dates (`datetime.date`). The number of days from date A to
  date B is `(B - A).days`. "Today" is the date the injected clock reports.
