# Prescriptions

Medicines prescribed during an appointment, dosed by the animal's weight. This
lives in the new module `vetdesk/prescriptions.py`. Prescriptions are kept in
the store: add to `InMemoryStore` whatever it needs for that, keeping the
methods listed in `api.md` as they are.

## The formulary

Only these drugs may be prescribed.

| Code | Drug | Species | Tablet strength (mg) | Dose (mg per kg) | Price per tablet | Controlled | Most repeats |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `AMOX` | Amoxicillin | dog, cat | 250 | 10 | 0.45 | no | 2 |
| `METRO` | Metronidazole | dog, cat | 200 | 15 | 0.38 | no | 1 |
| `ENRO` | Enrofloxacin | dog, cat, rabbit | 50 | 5 | 0.62 | no | 2 |
| `CARP` | Carprofen | dog | 50 | 4 | 0.55 | no | 5 |
| `GABA` | Gabapentin | dog, cat | 100 | 10 | 0.71 | yes | 0 |
| `TRAM` | Tramadol | dog | 50 | 4 | 0.49 | yes | 0 |

Prices are net of VAT.

## Working out a prescription

1. **Tablets per dose.** The animal's weight in kilograms times the dose, divided
   by the tablet strength: `weight_g * dose / (1000 * strength)`. This is
   rounded to a whole number of tablets, an exact half to the even number. When
   the result is 0, it is 1: every dose is at least one tablet.
2. **Quantity.** Tablets per dose times doses per day times days.

So a 62.5 kg dog on amoxicillin takes 2.5 rounded, that is 2 tablets a dose,
and a 4 kg cat takes 0.16 rounded, that is 0, so 1 tablet a dose.

## Limits

`prescribe` refuses with `ValidationError`:

- an appointment whose status is not `arrived` or `completed`;
- a drug code that is not in the formulary, or a drug that is not given to the
  animal's species;
- an animal with no recorded weight;
- doses per day other than 1, 2 or 3;
- days below 1 or above 28. A controlled drug may be prescribed for at most 7
  days;
- repeats below 0 or above the drug's most repeats. A controlled drug has no
  repeats.

An unknown appointment raises `NotFound`. Repeats are recorded on the
prescription only; dispensing a repeat is not part of this release.

## On the invoice

This extends the lines of `invoices.md` for a `completed` appointment. The lines
are now, in this order:

1. the appointment fee;
2. the treatment lines;
3. **prescriptions**: one line for each prescription made on the appointment,
   in the order made. Code: `RX-` followed by the drug code, for example
   `RX-AMOX`. Description: the drug name. Quantity: the prescription's
   quantity. Unit amount: the price per tablet;
4. **dispensing fee**: when the appointment has at least one prescription, one
   line with code `DISPENSE`, description `Dispensing fee`, quantity the number
   of prescriptions and unit amount 3.75;
5. the senior discount, which stays on the appointment fee only.

VAT is worked out as before, once, on the net total of all lines.

## Names

- `Prescription(id, appointment_id, animal_id, drug, tablets_per_dose,
  doses_per_day, days, quantity, repeats)`, a frozen dataclass. `drug` is the
  drug code. Ids are `RX0001`, `RX0002` and so on, in the order prescriptions
  are made, across all animals.
- `prescribe(store, appointment_id, drug, doses_per_day, days, repeats=0) ->
  Prescription`: works out, checks and stores a prescription.
- `prescriptions_for(store, animal_id) -> list[Prescription]`: the animal's
  prescriptions in the order made. An unknown animal raises `NotFound`.
