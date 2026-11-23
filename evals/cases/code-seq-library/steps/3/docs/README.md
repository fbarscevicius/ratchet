# Harrowdale Libraries circulation: documentation

The `lending` package runs circulation for the branches of Harrowdale
Libraries: branches, members, items, loans, returns, renewals and overdue
fines. Release 1 added holds and member accounts, release 2 pickup branches for
holds and lost items. The current release, release 3, adds branch closures and
automatic renewals.

Files in this directory:

- `api.md`: public names, signatures and fields of the existing package.
- `members.md`: branches, members, age, member categories and loan limits.
- `loans.md`: items, loan periods, lending, returns and renewals.
- `fines.md`: overdue fines.
- `reports.md`: the overdue report.
- Release 1:
  - `holds.md`: holds on items that are out on loan.
  - `accounts.md`: member accounts, payments and the borrowing block.
- Release 2:
  - `pickup.md`: pickup branches for holds and items in transit.
  - `lost-items.md`: declaring items lost, and lost items that are found.
- The current release, release 3:
  - `closures.md`: days on which a branch is closed.
  - `autorenew.md`: automatic renewal of loans that are about to fall due.

The issue tracker is the `issues/` directory at the top of the repository, one
file per issue.

## How to read these files together

1. The documents describe the agreed behaviour. Where the code and a document
   differ, the document is right and the code is wrong.
2. Each release adds documents. The documents of earlier releases stay in
   force. A later document changes an earlier rule only where it says so in
   words; everything else in the earlier document still holds.
3. An issue with status `open` is work to do. An issue with status `wontfix`
   must not be implemented, in any form. Its file says why.
4. Behaviour that no document and no open issue describes stays as it is.

## Conventions

- Money is an integer number of pence. Amounts are written with two decimals,
  so `8.00` in a document means 800 pence.
- Whenever a rule asks for a share of an amount to be rounded to a whole
  number, an exact half goes to the even number: 12.5 becomes 12, 13.5 becomes
  14. `lending.money.round_half_even` does this.
- Dates are calendar dates (`datetime.date`). "Today" is the date the injected
  clock reports. "7 days after" a date is that date plus 7 calendar days.
- A "dataclass" in these documents is a `dataclasses.dataclass`; "frozen" means
  `frozen=True`. Fields are listed in their order.
