# Hollin Vale surgery library: documentation

The `vetdesk` package runs the reception desk of the Hollin Vale Veterinary
Surgery: owners, animals, appointments, treatments and the day list, since
release 1 invoices and vaccination reminders, and since release 2 prescriptions
and owner accounts. Release 3 adds two features, each described in its own
file, and changes one earlier rule. Every document of releases 1 and 2 still
applies, except where `changes.md` says otherwise.

Files in this directory:

- `api.md`: public names, signatures and fields of the package as it was
  before release 1.
- `owners-and-animals.md`: owners, animals and ages.
- `appointments.md`: appointment kinds, booking, status changes and the day
  list.
- `treatments.md`: the price list and recording treatments.
- Release 1:
  - `invoices.md`: invoices for appointments.
  - `reminders.md`: vaccination due dates and reminders.
- Release 2:
  - `prescriptions.md`: prescriptions, and how they appear on the invoice.
  - `accounts.md`: payments, owner balances and aged debt.
- Release 3:
  - `plans.md`: the health plan, and how it changes the invoice.
  - `claims.md`: insurance claims, and how direct claims change the account.
  - `changes.md`: an earlier rule that this release changes.

The issue tracker is the `issues/` directory at the top of the repository, one
file per issue.

## How to read these files together

1. The documents describe the agreed behaviour. Where the code and a document
   differ, the document is right and the code is wrong.
2. An issue with status `open` is work to do. An issue with status `wontfix`
   must not be implemented, in any form. Its file says why.
3. Behaviour that no document and no open issue describes stays as it is.
4. Where a later document extends a rule of an earlier document, both apply:
   the earlier rule holds for everything the extension does not cover.
5. `changes.md` replaces the earlier rule it names. Where it and an earlier
   document differ, `changes.md` is right.

## Conventions

- Money is an integer number of pence. Amounts are written with two decimals,
  so `42.50` in a document means 4250 pence. Prices in this repository are net
  of VAT unless a document says otherwise.
- Whenever a rule asks for a share of an amount to be rounded to a whole number
  of pence, or a count to be rounded to a whole number, an exact half goes to
  the even number: 637.5 becomes 638, 1462.5 becomes 1462 and 2.5 becomes 2.
  `vetdesk.money.round_half_even` does this.
- Dates are calendar dates (`datetime.date`). "Today" is the date the injected
  clock reports.
- Clock times are text `HH:MM` on a 24-hour clock, for example `09:45`.
