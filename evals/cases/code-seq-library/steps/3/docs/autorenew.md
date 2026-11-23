# Automatic renewals

Each morning the library renews the loans that are about to fall due, so
members need not ask. Automatic renewals live in the new module
`lending/autorenew.py`.

## Which loans

`renew_due_loans(library)` looks at every open loan whose `due_on` is today or
one of the next 3 days: from today to 3 days after today, both included. A loan
that is already overdue (`due_on` before today) and a loan due later than 3
days after today are left alone and do not appear in the result.

## Renewing or refusing

The loans are taken in barcode order. A loan is refused when one of these
reasons applies. When more than one applies, the reason given is the first of
them in this table:

| Reason | Applies when |
| --- | --- |
| `blocked` | the loan's member is blocked (`accounts.md`, as changed below) |
| `hold` | the item has a `waiting` hold |
| `limit` | the loan has already been renewed 2 times |

A refused loan is not changed. Every other loan is renewed: `renewals` goes up
by 1 and the new `due_on` is the old `due_on` plus the loan period of the
item's kind (`loans.md`), then moved to `next_open_day` of the item's branch
(`closures.md`). An automatic renewal counts from the old due date, while
`Library.renew` counts from today.

## Result

`renew_due_loans` returns a dict with two keys, both present even when empty:

- `"renewed"`: the barcodes of the renewed loans, in barcode order;
- `"refused"`: a dict of barcode to reason, for the refused loans.

## Change to the borrowing block of accounts.md

From this release the borrowing block of `accounts.md` changes in two ways:

- a member is blocked when their balance is 5.00 or more (it was 10.00). A
  member whose balance is below 5.00 is not blocked;
- a blocked member cannot place a hold either: `place_hold` refuses them with
  `ValidationError`.

`Library.lend` and `Library.renew` go on refusing a blocked member as before.

## Names

- `renew_due_loans(library) -> dict`
