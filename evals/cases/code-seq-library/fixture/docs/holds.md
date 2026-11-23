# Holds

A member can place a hold on an item that is out on loan, to borrow it when it
comes back. Holds live in the new module `lending/holds.py`.

## The hold record

`Hold(id, barcode, member_id, placed_on, status="waiting", ready_on=None,
expires_on=None)`, a dataclass that is not frozen.

- `id`: `H1`, `H2`, and so on, numbered in the order holds are placed, across
  all items and members.
- `placed_on`: the day the hold was placed.
- `status`: one of the codes below.
- `ready_on`, `expires_on`: set when the hold becomes ready, `None` before.

| Status | Meaning |
| --- | --- |
| `waiting` | in the queue for the item |
| `ready` | the item is kept at the library for this member |
| `collected` | the member borrowed the item |
| `cancelled` | cancelled before it was collected |
| `expired` | was ready, but not collected in time |

A hold is active while its status is `waiting` or `ready`.

## Placing a hold

`place_hold(library, member_id, barcode)` makes a hold with status `waiting`
and `placed_on` today, stores it and returns it. It is refused with
`ValidationError` when:

- the item is on the shelf and has no active hold. An item on the shelf with
  no hold can be borrowed directly; an item on the shelf that is kept for
  someone (it has a `ready` hold) can be held;
- the member has the item on loan;
- the member already has an active hold on the item;
- the member already has as many active holds as their category allows, by
  their category today:

  | Category | Most active holds |
  | --- | --- |
  | `junior` | 3 |
  | `adult` | 6 |
  | `senior` | 6 |

An unknown member or item raises `NotFound`.

## The queue

`queue(store, barcode)` returns the item's `waiting` holds in queue order: the
earliest `placed_on` first, and holds placed on the same day in the order they
were placed. An item with no waiting hold gives an empty list; an unknown item
raises `NotFound`. "The first hold in the queue" in any rule means the first
hold of this list.

`get_hold(store, hold_id)` returns the hold; an unknown id raises `NotFound`.

## When the item comes back

After `Library.return_item` has closed the loan and worked out the fine, the
first hold in the queue of the item, if there is one, is made ready:

- **Making a hold ready** sets its status to `ready`, `ready_on` to today and
  `expires_on` to 7 days after `ready_on`.

While an item has a `ready` hold, only that hold's member may borrow it:
`Library.lend` refuses anyone else with `ValidationError`. When that member
borrows the item, the hold's status becomes `collected`.

## Expiry

A ready hold can be collected up to and including its `expires_on` day.
`expire_holds(library)` sets every `ready` hold whose `expires_on` is before
today to `expired`, and then makes the first hold in that item's queue ready,
if there is one. It returns the holds it expired, in the order they were
placed.

## Cancelling

`cancel_hold(library, hold_id)` sets a `waiting` or `ready` hold to
`cancelled`, stores it and returns it. When the cancelled hold was `ready`, the
first hold in the item's queue is made ready, if there is one. Cancelling a
hold with any other status is refused with `ValidationError`; an unknown id
raises `NotFound`.

## Renewals

A loan cannot be renewed while its item has a `waiting` hold: `Library.renew`
refuses it with `ValidationError`.

## Names

- `Hold`, the dataclass above.
- `place_hold(library, member_id, barcode) -> Hold`
- `queue(store, barcode) -> list[Hold]`
- `get_hold(store, hold_id) -> Hold`
- `expire_holds(library) -> list[Hold]`
- `cancel_hold(library, hold_id) -> Hold`
