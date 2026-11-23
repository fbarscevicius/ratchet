# Public API

Everything listed here is public. Names, argument order, argument names, field
names and return types stay as they are. New work may add names, may add
optional arguments after the existing ones, and may add fields with defaults
after the existing ones. It may not rename, reorder or remove the ones below.
The new names of a release are listed in that release's feature files.

## lending.errors

`LendingError(Exception)` is the base of every package error. Its subclasses
are `ValidationError`, `NotFound` and `StorageError`.

## lending.models

- `Branch(code, name)`, frozen. See `members.md`, "Branches".
- `Member(id, name, born_on, home_branch)`, frozen. See `members.md`,
  "Members".
- `Item(barcode, title, kind, branch, price_pence)`, frozen. See `loans.md`,
  "Items".
- `Loan(id, barcode, member_id, borrowed_on, due_on, returned_on=None,
  renewals=0, fine_pence=0)`. See `loans.md`.
- `KINDS`: the item kinds, see `loans.md`.

## lending.clock

`Clock().today()`, and `FixedClock(day)` with `today()`, `set(day)` and
`advance(days=1)`.

## lending.money

`round_half_even(numerator, denominator)`, `format_pence(pence)`,
`parse_pence(text)`.

## lending.members

- `age_on(born_on, day) -> int`: the age on `day`, see `members.md`.
- `member_category(member, day) -> str`: `junior`, `adult` or `senior`.
- `LOAN_LIMITS`: category to the most items on loan at once.

## lending.loans

- `LOAN_DAYS`: kind to loan period in days.
- `MAX_RENEWALS`: the most renewals of one loan.
- `due_date(kind, day) -> date`: the due date of an item of this kind lent on
  `day`.

## lending.fines

- `days_late(due_on, returned_on) -> int`
- `overdue_fine(item, member, due_on, returned_on) -> int`: the fine in pence.

See `fines.md`.

## lending.storage

`InMemoryStore()` and `JsonStore(path)` have the same methods: `add_branch`,
`get_branch(code)`, `branches()`, `add_member`, `get_member(member_id)`,
`members()`, `add_item`, `get_item(barcode)`, `items()`, `add_loan`,
`get_loan(loan_id)`, `update_loan(loan)` and `loans(barcode=None,
member_id=None)`. Getters raise `NotFound` for an unknown key. `branches()` is
sorted by code, `members()` by id, `items()` by barcode. `loans()` returns
loans in the order they were added.

A `JsonStore` writes its file after every change. A `JsonStore` opened again on
the same path holds everything the store held, including whatever later
releases add to the store. A file that is not a valid store raises
`StorageError`.

## lending.reports

`overdue_report(store, day) -> str`, see `reports.md`.

## lending.service

`Library(store, clock)` with:

- `add_branch(branch) -> Branch`
- `join(member) -> Member`
- `add_item(item) -> Item`
- `lend(barcode, member_id) -> Loan`
- `return_item(barcode) -> Loan`
- `renew(barcode) -> Loan`
- `open_loan(barcode) -> Loan or None`: the item's open loan.
- `open_loans(member_id) -> list[Loan]`: the member's open loans, in the order
  they were made.
