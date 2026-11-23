# Public API

Everything listed here is public. Names, argument order, argument names, field
names and return types stay as they are. New work may add names and fields; it
may not rename or remove the ones below. The new names of each release are
listed in that release's feature files.

## vetdesk.errors

`ClinicError(Exception)` is the base of every package error. Its subclasses are
`ValidationError` and `NotFound`.

## vetdesk.models

- `Owner(id, name, phone, email=None)`, frozen. See `owners-and-animals.md`.
- `Animal(id, name, species, born_on, owner_id, weight_g=None)`, frozen.
  `species` is one of `dog`, `cat` and `rabbit`. `weight_g` is the last
  recorded weight in grams. See `owners-and-animals.md`.
- `Appointment(id, animal_id, vet, day, start, kind, status="booked")`.
  `status` is one of `booked`, `arrived`, `completed`, `cancelled` and
  `no_show`. See `appointments.md`.
- `TreatmentLine(appointment_id, code, quantity=1)`, frozen. See
  `treatments.md`.
- `DayRow(number, start, end, vet, appointment_id, animal, owner, kind)`,
  frozen. One row of the day list, see `appointments.md`.

## vetdesk.clock

`Clock().today()`, and `FixedClock(day)` with `today()`, `set(day)` and
`advance(days=1)`.

## vetdesk.money

`round_half_even(numerator, denominator)` and `format_pence(pence)`.

## vetdesk.dates

`age_on(born_on, day) -> int`: whole years, see `owners-and-animals.md`.

## vetdesk.treatments

`CATALOGUE`, a dict from treatment code to `(name, price_pence, species)`, and
`lookup(code)`. See `treatments.md`.

## vetdesk.appointments

- `KINDS`, a dict from appointment kind to `(minutes, fee_pence)`.
- `parse_clock(text) -> int` (minutes after midnight) and
  `format_clock(minutes) -> str`.
- `duration(kind) -> int`, in minutes.
- `ends_at(appointment) -> str`: the clock time the appointment ends.
- `day_list(store, day, vet=None) -> list[DayRow]`.

## vetdesk.storage

`InMemoryStore()` with `add_owner`, `get_owner(owner_id)`, `owners()`,
`add_animal`, `get_animal(animal_id)`, `update_animal(animal)`,
`animals(owner_id=None)`, `add_appointment`, `get_appointment(appointment_id)`,
`update_appointment(appointment)`, `appointments(day=None, animal_id=None)`,
`add_treatment(line)` and `treatments(appointment_id=None)`. Getters raise
`NotFound` for an unknown key. `owners()` and `animals()` are sorted by id.
`appointments()` returns appointments in the order they were added and
`treatments()` returns lines in the order they were recorded. Getters return
copies: changing a returned appointment does not change the store.

## vetdesk.service

`ClinicDesk(store, clock)` with:

- `add_owner(owner) -> Owner`
- `register(animal) -> Animal`
- `set_weight(animal_id, weight_g) -> Animal`
- `book(animal_id, vet, day, start, kind) -> Appointment`
- `arrive(appointment_id) -> Appointment`
- `complete(appointment_id) -> Appointment`
- `cancel(appointment_id) -> Appointment`
- `no_show(appointment_id) -> Appointment`
- `record_treatment(appointment_id, code, quantity=1) -> TreatmentLine`
- `treatments(appointment_id) -> list[TreatmentLine]`
- `day_list(day, vet=None) -> list[DayRow]`
