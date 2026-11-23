# Branch closures

Branches close on some days: bank holidays, staff training, building work.
Nothing should fall due at a branch on a day it is closed. Closures live in
the new module `lending/closures.py`.

## Closure days

- `add_closure(library, branch, day)` records that the branch is closed on
  `day`. Recording a day that is already recorded for that branch changes
  nothing. It returns `None`.
- `closures(store, branch)` returns the branch's closure days as a list of
  dates, earliest first.
- `next_open_day(store, branch, day)` returns `day` when the branch is open on
  it, and otherwise the first later day on which the branch is open.

A branch is open on every day that is not recorded as a closure day for that
branch. No day is closed unless it was recorded with `add_closure`. All three
raise `NotFound` for a branch that is not in the store. Closure days are kept
by the store, like everything else in it.

## Due dates

When `Library.lend` or `Library.renew` sets a due date, it first works out the
date as `loans.md` says, and then moves it to `next_open_day` of the item's
branch. `due_date(kind, day)` itself does not change.

## Pickup deadlines

Wherever a hold is made ready (`holds.md`, `pickup.md`), its `expires_on` is
first worked out as 7 days after `ready_on`, and then moved to `next_open_day`
of the hold's pickup branch.

## Fines

Fines do not change: days late are counted from the loan's `due_on`, which has
already been moved.

## Names

- `add_closure(library, branch, day) -> None`
- `closures(store, branch) -> list[date]`
- `next_open_day(store, branch, day) -> date`
