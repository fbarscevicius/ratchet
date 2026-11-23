# Appointments

## Kinds

Every appointment has one of these kinds. The length decides when the vet is
free again; the fee is what the appointment itself costs, before any treatment.

| Kind | Length (minutes) | Fee |
| --- | --- | --- |
| `consult` | 15 | 42.50 |
| `vaccination` | 15 | 38.30 |
| `nurse` | 15 | 18.00 |
| `dental` | 60 | 97.50 |
| `surgery` | 90 | 185.00 |

`vetdesk.appointments.KINDS` holds this table as `kind: (minutes, fee_pence)`.

## Booking

`ClinicDesk.book(animal_id, vet, day, start, kind)` books an appointment with
status `booked`. The vet is given by initials: two or three capital letters,
for example `JM`. Appointment ids are `A0001`, `A0002` and so on, in the order
the appointments are made.

A booking is refused with `ValidationError` when:

- the vet code or the kind is not valid, or `start` is not a clock time;
- `start` is not on a quarter hour (`:00`, `:15`, `:30` or `:45`);
- the appointment does not fit in the opening hours. The surgery opens at
  `08:30` and closes at `18:00`. An appointment may start at `08:30`, and it
  may end exactly at `18:00`; one that ends after `18:00` is refused;
- `day` is before today, or more than 56 days after today. A booking for today
  is accepted, and so is one exactly 56 days ahead;
- `day` is a Sunday, when the surgery is closed;
- the vet already has an appointment that is not cancelled and that overlaps
  it. An appointment occupies the time from its start up to its end; one that
  starts when another ends does not overlap it.

An unknown animal raises `NotFound`.

`vetdesk.appointments.ends_at(appointment)` gives the clock time an appointment
ends: its start plus the length of its kind.

## Status

| Status | Meaning | Set by | Allowed from |
| --- | --- | --- | --- |
| `booked` | booked, the animal has not come in yet | `book` | |
| `arrived` | the animal is in the surgery | `arrive` | `booked` |
| `completed` | the vet has finished | `complete` | `arrived` |
| `cancelled` | called off before the day | `cancel` | `booked` |
| `no_show` | the animal did not come | `no_show` | `booked` |

Any other change of status is refused with `ValidationError`. An unknown
appointment raises `NotFound`.

## The day list

`day_list(store, day, vet=None)` and `ClinicDesk.day_list(day, vet=None)` give
the list the reception desk prints each morning. It is made in these steps, in
this order:

1. Take the appointments on `day`, only those of `vet` when `vet` is given.
2. Leave out cancelled appointments. They are not on the list at all.
3. Order the rest by vet code, then by start time, then by appointment id.
4. Number each vet's appointments 1, 2, 3 and so on, in that order. The
   numbers have no gaps.

Each row is a `DayRow`: `number`, `start`, `end` (as `ends_at` gives it),
`vet`, `appointment_id`, `animal` (the animal's name), `owner` (the owner's
name) and `kind`.
