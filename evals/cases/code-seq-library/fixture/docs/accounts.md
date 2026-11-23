# Member accounts

Every member has an account that records what they are charged and what they
pay. Accounts live in the new module `lending/accounts.py`.

## Account lines

`AccountLine(id, member_id, day, kind, amount_pence, barcode=None)`, a frozen
dataclass.

- `id`: `A1`, `A2`, and so on, numbered in the order lines are posted, across
  all members.
- `day`: the day the line was posted.
- `kind`: one of the codes below.
- `amount_pence`: above 0 for a charge, below 0 for a payment.
- `barcode`: the barcode of the item a charge is for; `None` for a payment.

| Kind | Posted by | Amount |
| --- | --- | --- |
| `fine` | a return with an overdue fine above 0 | the fine |
| `payment` | `pay` | minus the amount paid |

## Fines

When `Library.return_item` works out a fine above 0, it posts a `fine` line for
the loan's member, on the day of the return, for the fine, with the item's
barcode. A fine of 0 posts no line. The loan's `fine_pence` still holds the
fine.

## Statement and balance

- `statement(store, member_id)` returns the member's lines in the order they
  were posted.
- `balance(store, member_id)` returns the sum of `amount_pence` over the
  member's lines: 0 for a member with no lines.

Both raise `NotFound` for an unknown member.

## Payments

`pay(library, member_id, amount_pence)` posts a `payment` line for the member,
on today's date, with `amount_pence` minus the amount paid and no barcode, and
returns it. It is refused with `ValidationError` when the amount is not a whole
number above 0, or is more than the member's balance. An unknown member raises
`NotFound`.

## Borrowing block

A member whose balance is 10.00 or more is blocked. `Library.lend` refuses to
lend to a blocked member, and `Library.renew` refuses to renew a loan of a
blocked member, both with `ValidationError`. A member whose balance is below
10.00 is not blocked.

## Names

- `AccountLine`, the dataclass above.
- `statement(store, member_id) -> list[AccountLine]`
- `balance(store, member_id) -> int`
- `pay(library, member_id, amount_pence) -> AccountLine`
