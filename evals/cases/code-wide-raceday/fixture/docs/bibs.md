# Race numbers (bibs)

Each entry gets a race number, its bib, before race day. Bib allocation lives
in the new module `raceday/bibs.py`. Numbers are per race: two races may use
the same numbers.

## Numbers

- Numbers are whole numbers from 1 up.
- A number whose last two digits are 13 is never given out: 13, 113, 213 and so
  on. These are the barred numbers.
- Two entries of one race never hold the same number.

## Allocation

`allocate_bibs(store, race_id)` gives a number to every entry of the race that
has none:

1. Entries that already hold a number keep it.
2. Entries with no number are taken in order of `entered_on`, earliest first,
   and entries made on the same day in order of runner id.
3. Each in turn gets the lowest number that is not barred and not held by
   another entry of the race.

It stores the entries it changes and returns a dict of runner id to the number
given, for the entries that were given a number by this call.

## Choosing a number

`assign_bib(store, race_id, runner_id, number)` gives the entry the number it
asks for, replacing any number it held, stores it and returns the entry. It
raises `ValidationError` for a number below 1, a barred number, or a number
held by another entry of the race, and `NotFound` for an unknown entry.

## Names

- `allocate_bibs(store, race_id) -> dict`
- `assign_bib(store, race_id, runner_id, number) -> Entry`
