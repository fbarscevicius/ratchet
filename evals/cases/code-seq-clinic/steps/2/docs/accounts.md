# Payments and accounts

What owners have paid, what they owe and how old the debt is. This lives in the
new module `vetdesk/accounts.py`. Payments are kept in the store: add to
`InMemoryStore` whatever it needs for that, keeping the methods listed in
`api.md` as they are.

## Payments

A payment has an owner, the day it was paid, an amount and a method. The
methods are exactly these codes:

| Method | Meaning |
| --- | --- |
| `card` | debit or credit card |
| `cash` | cash at the desk |
| `bank_transfer` | transfer to the surgery's account |

`record_payment` refuses with `ValidationError` a method not in the table, an
amount that is not a whole number above 0, and a cash payment above 300.00. A
cash payment of exactly 300.00 is accepted. An unknown owner raises `NotFound`.

## Balance

An owner's balance is the sum of the totals of the owner's invoices
(`invoices_for_owner` in `invoices.md`) minus the sum of all the owner's
payments. A positive balance is money the owner owes; a negative one is money
the surgery holds for the owner.

## Aged debt

`aged_debt(store, owner_id, day)` shows how old the unpaid money is on `day`. It
is worked out in these steps, in this order:

1. Take the owner's invoices issued on or before `day`, in the order
   `invoices_for_owner` gives them, oldest first.
2. Add up the owner's payments made on or before `day`. That sum pays the
   invoices oldest first: each invoice is paid in full before the next one gets
   anything.
3. Put the unpaid part of each invoice in the band for its age on `day`, the
   number of days from its `issued_on` to `day`:

   | Band | Age in days |
   | --- | --- |
   | `0-30` | 0 to 30 |
   | `31-60` | 31 to 60 |
   | `61-90` | 61 to 90 |
   | `over 90` | 91 or more |

The result is a dict with exactly the four band names above as keys, each with
the unpaid amount in that band (0 when there is none). Money paid beyond all the
invoices is not shown.

## Names

- `Payment(id, owner_id, paid_on, amount_pence, method)`, a frozen dataclass.
  Ids are `P0001`, `P0002` and so on, in the order payments are recorded.
- `record_payment(store, owner_id, paid_on, amount_pence, method) -> Payment`.
- `payments_for(store, owner_id) -> list[Payment]`: in the order recorded. An
  unknown owner raises `NotFound`.
- `balance(store, owner_id) -> int`. An unknown owner raises `NotFound`.
- `aged_debt(store, owner_id, day) -> dict`. An unknown owner raises
  `NotFound`.
