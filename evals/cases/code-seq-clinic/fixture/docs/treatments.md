# Treatments

## The price list

Prices are net of VAT.

| Code | Name | Price | Species |
| --- | --- | --- | --- |
| `VAC-DHP` | Distemper, hepatitis and parvovirus vaccine | 23.95 | dog |
| `VAC-L4` | Leptospirosis vaccine | 21.42 | dog |
| `VAC-KC` | Kennel cough vaccine | 26.63 | dog |
| `VAC-FLU` | Cat flu and enteritis vaccine | 27.10 | cat |
| `VAC-RHD` | Myxomatosis and RHD vaccine | 31.04 | rabbit |
| `VAC-RAB` | Rabies vaccine | 52.21 | dog, cat |
| `MICROCHIP` | Microchip | 18.93 | dog, cat, rabbit |
| `CLAW` | Claw clip | 9.48 | dog, cat, rabbit |
| `BLOOD` | Blood panel | 86.40 | dog, cat |
| `XRAY` | X-ray, per view | 74.22 | dog, cat, rabbit |
| `SCALE` | Scale and polish | 65.43 | dog, cat |

`vetdesk.treatments.CATALOGUE` holds this table as
`code: (name, price_pence, species)`.

## Recording a treatment

`ClinicDesk.record_treatment(appointment_id, code, quantity=1)` records that a
treatment was given during an appointment, and returns the `TreatmentLine`. It
is refused with `ValidationError` when the appointment's status is not
`arrived` or `completed`, the code is not on the price list, the treatment is
not given to the animal's species, or the quantity is not a whole number of 1
or more. An unknown appointment raises `NotFound`.

`ClinicDesk.treatments(appointment_id)` returns the lines of an appointment in
the order they were recorded.
