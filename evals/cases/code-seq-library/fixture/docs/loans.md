# Items, loans, returns and renewals

## Items

An item has a barcode, a title, a kind, the branch that owns it (`branch`, a
branch code) and a replacement price in pence (`price_pence`).
`Library.add_item` refuses a kind not in the table below, a price that is not a
whole number of 0 or more, and a barcode already in use with
`ValidationError`, and a branch that is not in the store with `NotFound`.

## Loan periods

| Kind | Loan period |
| --- | --- |
| `book` | 21 days |
| `audiobook` | 21 days |
| `dvd` | 7 days |
| `magazine` | 7 days |

`LOAN_DAYS` holds this table. `due_date(kind, day)` is the day that many days
after `day`.

## Lending

`Library.lend(barcode, member_id)` makes a loan: `borrowed_on` today, `due_on`
`due_date(kind, today)`, `renewals` 0, `fine_pence` 0 and no `returned_on`.
Loan ids are `LN1`, `LN2`, and so on, numbered in the order loans are made.

A loan is open while it has no `returned_on`. An item is on loan while it has
an open loan, and on the shelf otherwise.

Lending is refused with `ValidationError` when:

- the item is on loan;
- the member already has as many open loans as their category's loan limit
  (`members.md`).

An unknown item or member raises `NotFound`.

## Returns

`Library.return_item(barcode)` closes the item's open loan: `returned_on`
becomes today and `fine_pence` the overdue fine of `fines.md`. It returns the
loan. An item with no open loan is refused with `ValidationError`; an unknown
item raises `NotFound`.

## Renewals

`Library.renew(barcode)` extends the item's open loan: `due_on` becomes
`due_date(kind, today)`, counted from today, and `renewals` goes up by 1. It
returns the loan.

Renewal is refused with `ValidationError` when:

- the item has no open loan;
- the loan is overdue: its `due_on` is before today;
- the loan has already been renewed 2 times. A loan can be renewed at most
  twice; `MAX_RENEWALS` is 2.
