# Lost items

A member who cannot find an item they borrowed can declare it lost and pay for
it. Lost items live in the new module `lending/lost.py`; this file also changes
`Loan`, `Library.return_item` and the account line kinds of `accounts.md`.

## The loan record

`Loan` gains one field, added after the existing ones:

`Loan(id, barcode, member_id, borrowed_on, due_on, returned_on=None,
renewals=0, fine_pence=0, lost_on=None)`

A loan is open while it has neither a `returned_on` nor a `lost_on`. This
replaces the definition in `loans.md`; every rule about open loans, items on
loan and items on the shelf uses it. A lost item is not on loan and is not on
the shelf: it cannot be lent (`Library.lend` refuses with `ValidationError`)
until it is found.

## Declaring an item lost

`declare_lost(library, barcode)` takes the item's open loan through these
steps, in this order, and returns the loan:

1. **Fine.** The overdue fine is worked out as for a return today
   (`fines.md`) and stored in the loan's `fine_pence`. When it is above 0, a
   `fine` line is posted for it.
2. **Replacement.** A `lost` line is posted for the item's `price_pence`.
3. **Processing.** A `processing` line is posted for 5.00.
4. **Close.** The loan's `lost_on` becomes today. Its `returned_on` stays
   `None`.

All three lines are posted for the loan's member, on today's date, with the
item's barcode. Every member pays the processing charge, juniors included.
Holds on the item are left as they are.

An item with no open loan is refused with `ValidationError`; an unknown item
raises `NotFound`.

## A lost item is found

`Library.return_item(barcode, at_branch=None)` accepts an item whose latest
loan is lost and has no `returned_on`:

- the lost loan's `returned_on` becomes today. No fine is worked out again and
  no `fine` line is posted: the fine was settled when the item was declared
  lost;
- when today is no more than 60 days after `lost_on`, a `refund` line is
  posted for minus the item's `price_pence`, with the item's barcode. An item
  found on the 60th day after `lost_on` is refunded; one found on the 61st day
  or later is not. The fine and the processing charge are never refunded;
- the item is on the shelf again, and the first hold in its queue is made
  ready as for any return (`pickup.md`).

It returns the loan.

## Account line kinds

The kind table of `accounts.md` is now:

| Kind | Posted by | Amount |
| --- | --- | --- |
| `fine` | a return, or `declare_lost`, with an overdue fine above 0 | the fine |
| `payment` | `pay` | minus the amount paid |
| `lost` | `declare_lost` | the item's `price_pence` |
| `processing` | `declare_lost` | 5.00 |
| `refund` | a lost item found within 60 days | minus the item's `price_pence` |

Every line counts in the balance, so lost charges count towards the borrowing
block.

## Names

- `Loan` gains `lost_on`.
- `declare_lost(library, barcode) -> Loan`, in `lending/lost.py`.
