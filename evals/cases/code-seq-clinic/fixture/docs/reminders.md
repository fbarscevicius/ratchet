# Vaccination reminders

When each animal's next vaccination is due, and which owners to remind. This
lives in the new module `vetdesk/reminders.py`.

## Vaccines and booster intervals

A vaccination is a treatment line whose code is in this table. The booster
interval is the time from one dose to the next.

| Code | Vaccine | Booster interval (months) |
| --- | --- | --- |
| `VAC-DHP` | distemper, hepatitis and parvovirus | 36 |
| `VAC-L4` | leptospirosis | 12 |
| `VAC-KC` | kennel cough | 12 |
| `VAC-FLU` | cat flu and enteritis | 12 |
| `VAC-RHD` | myxomatosis and RHD | 12 |
| `VAC-RAB` | rabies | 36 |

## Due dates

1. Only treatment lines on appointments with status `completed` count. The day
   a vaccine was given is the day of that appointment.
2. For each animal and vaccine, only the latest day the vaccine was given
   counts.
3. The vaccine is due on that day plus the booster interval in months: the same
   day of the month, that many months later. When that month is too short, the
   due date is the last day of the month, so 29 February 2024 plus 12 months is
   28 February 2025.

## Reminders

`reminders(store, day)` lists the reminders to send on `day`. There is one
reminder for each animal and vaccine whose due date is from `day` to 21 days
after `day`, both inclusive. A vaccine that fell due before `day` gets no
reminder.

An animal that already has an appointment of kind `vaccination` with status
`booked` on a day from `day` to 30 days after `day`, both inclusive, gets no
reminders at all on `day`.

Reminders are ordered by due date, then by owner id, then by animal id, then
by vaccine code.

## Names

- `Reminder(animal_id, owner_id, code, due_on)`, a frozen dataclass.
- `due_date(store, animal_id, code) -> date | None`: the due date of one
  vaccine for one animal, or `None` when the animal has never had it. An
  unknown animal raises `NotFound`; a code that is not in the table above
  raises `ValidationError`.
- `reminders(store, day) -> list[Reminder]`.
