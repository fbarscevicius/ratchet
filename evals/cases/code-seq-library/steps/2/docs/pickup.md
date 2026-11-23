# Pickup branches and transfers

Members can now collect a hold at any branch, not only where the item is. This
file adds to `holds.md` and to `Library.return_item`. Everything in `holds.md`
that this file does not change still holds.

## Pickup branch

`Hold` gains one field, added after the existing ones:

`Hold(id, barcode, member_id, placed_on, status="waiting", ready_on=None,
expires_on=None, pickup_branch=None)`

`place_hold(library, member_id, barcode, pickup_branch=None)` takes the code of
the branch where the member will collect the item. When it is `None`, the
pickup branch is the member's home branch. Every hold placed from this release
on has a `pickup_branch`. A branch that is not in the store raises `NotFound`.

## Where an item is handed in

`Library.return_item(barcode, at_branch=None)` takes the code of the branch
where the item is handed in. When it is `None`, that is the item's own branch
(`Item.branch`). A branch that is not in the store raises `NotFound`.

## A new status

The status table of `holds.md` gains `in_transit`: the item is on its way to
the hold's pickup branch. The full list of statuses is now:

| Status | Meaning |
| --- | --- |
| `waiting` | in the queue for the item |
| `in_transit` | the item is on its way to the pickup branch for this member |
| `ready` | the item is kept at the library for this member |
| `collected` | the member borrowed the item |
| `cancelled` | cancelled before it was collected |
| `expired` | was ready, but not collected in time |

A hold is active while its status is `waiting`, `in_transit` or `ready`. Every
rule of `holds.md` about active holds uses this wider meaning.

## Making a hold ready, now with a place

`holds.md` makes the first hold in the queue ready in three places: on a
return, after a ready hold expires, and after a ready hold is cancelled. In all
three the result now depends on where the item is:

- after a return, the item is at the branch where it was handed in;
- after a ready hold expires or is cancelled, the item is at that hold's
  pickup branch.

When the first hold's pickup branch is the branch where the item is, the hold
is made ready exactly as `holds.md` says. Otherwise its status becomes
`in_transit` and `ready_on` and `expires_on` stay `None`.

## Receiving an item

`receive_item(library, barcode, branch)` records that the item has arrived at
`branch`. The item's `in_transit` hold is made ready (status `ready`,
`ready_on` today, `expires_on` 7 days after), stored and returned. It is
refused with `ValidationError` when the item has no `in_transit` hold, or when
`branch` is not that hold's pickup branch. An unknown item or branch raises
`NotFound`.

## Other rules

- An `in_transit` hold cannot be cancelled: `cancel_hold` refuses it with
  `ValidationError`.
- An item with an `in_transit` hold cannot be lent to anyone, its member
  included, until it has been received: `Library.lend` refuses with
  `ValidationError`.

## Names

- `Hold` gains `pickup_branch`.
- `place_hold(library, member_id, barcode, pickup_branch=None) -> Hold`
- `receive_item(library, barcode, branch) -> Hold`, in `lending/holds.py`.
- `Library.return_item(barcode, at_branch=None) -> Loan`
