# Invoices

The invoice for an appointment: what was done, what it costs and the VAT on it.
Invoices live in the new module `vetdesk/invoices.py`. An invoice is worked out
from the store each time it is asked for; it is not stored.

## Which appointments have an invoice

An appointment with status `completed` or `no_show` has an invoice. Asking for
the invoice of an appointment with any other status raises `ValidationError`.
An unknown appointment raises `NotFound`.

## Lines

Each line has a code, a description, a quantity, a unit amount and an amount.
The amount is the unit amount times the quantity.

A `completed` appointment has these lines, in this order:

1. **Appointment fee.** Code: the appointment's kind in capital letters
   (`CONSULT`, `VACCINATION`, `NURSE`, `DENTAL`, `SURGERY`). Description:
   `Appointment: ` followed by the kind, for example `Appointment: consult`.
   Quantity 1, unit amount the kind's fee from `appointments.md`.
2. **Treatments.** One line for each treatment line recorded on the
   appointment, in the order recorded. Code: the treatment code. Description:
   the name on the price list. Quantity: the recorded quantity. Unit amount:
   the price on the price list.
3. **Senior discount.** Only for an animal that is a senior on the day of the
   appointment (see below). Code `SENIOR`, description `Senior pet discount`,
   quantity 1. The unit amount is minus 15% of the appointment fee, rounded to
   a whole penny. The discount is on the appointment fee only, never on
   treatments. A discount that comes to 0.00 gets no line.

A `no_show` appointment has one line and no other: code `NOSHOW`, description
`Missed appointment`, quantity 1, unit amount 20.00. Treatments and the senior
discount do not apply to it.

## Seniors

An animal is a senior when its age on the day of the appointment
(`owners-and-animals.md`) is at least:

| Species | Senior from age |
| --- | --- |
| dog | 8 |
| cat | 8 |
| rabbit | 6 |

So a dog is a senior from its eighth birthday on.

## Totals

- `net_pence` is the sum of the amounts of all lines.
- `vat_pence` is 20% of `net_pence`, rounded to a whole penny. VAT is worked out
  once, on the net total, never line by line.
- `total_pence` is `net_pence` plus `vat_pence`.

## Names

- `InvoiceLine(code, description, quantity, unit_pence, amount_pence)`, a
  frozen dataclass.
- `Invoice(number, appointment_id, owner_id, issued_on, lines, net_pence,
  vat_pence, total_pence)`, a frozen dataclass. `number` is `INV-` followed by
  the appointment id, for example `INV-A0007`. `owner_id` is the owner of the
  animal. `issued_on` is the day of the appointment. `lines` is a tuple of
  `InvoiceLine`.
- `invoice_for(store, appointment_id) -> Invoice`.
- `invoices_for_owner(store, owner_id) -> list[Invoice]`: the invoices of every
  appointment of every animal of the owner that has an invoice, ordered by the
  appointment's day, then its start time, then its id. An unknown owner raises
  `NotFound`; an owner with no invoices gets an empty list.
