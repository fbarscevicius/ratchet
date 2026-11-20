# Public API

Everything listed here is public. Names, argument order, argument names, field
names and return types stay as they are. New work may add names and fields; it
may not rename or remove the ones below. The new names of this release are
listed in the feature files.

## raceday.errors

`RaceError(Exception)` is the base of every package error. Its subclasses are
`ValidationError`, `NotFound` and `StorageError`.

## raceday.models

- `Club(code, name, affiliated=True)`, frozen. See `entries.md`, "Clubs".
- `Runner(id, name, born_on, sex, club=None)`, frozen. See `entries.md`,
  "Runners".
- `Race(id, name, held_on, distance_m, fee_pence, entry_closes)`, frozen. See
  `entries.md`, "Races".
- `Entry(race_id, runner_id, entered_on, bib=None, status="entered",
  seconds=None, penalty_seconds=0)`. `status` is one of `entered`,
  `withdrawn`, `finished`, `dnf` and `dq`. See `entries.md`, "Entries".
- `Placing(position, runner_id, bib, seconds, category, category_position)`,
  frozen. One row of the result list, see `results.md`.

## raceday.clock

`Clock().today()`, and `FixedClock(day)` with `today()`, `set(day)` and
`advance(days=1)`.

## raceday.money

`round_half_even(numerator, denominator)`, `format_pence(pence)`,
`parse_pence(text)`.

## raceday.timefmt

`parse_time(text) -> int` and `format_time(seconds) -> str`. See `results.md`,
"Times".

## raceday.categories

- `age_on(born_on, day) -> int`: the age on `day`, see `categories.md`.
- `category_for(born_on, sex, day) -> str`: the category code on `day`.
- `category_of(runner, race) -> str`: the runner's category code on the day
  the race is held.

## raceday.storage

`InMemoryStore()` and `JsonStore(path)` have the same methods: `add_club`,
`get_club(code)`, `clubs()`, `add_runner`, `get_runner(runner_id)`,
`runners()`, `add_race`, `get_race(race_id)`, `races()`, `add_entry`,
`get_entry(race_id, runner_id)`, `update_entry(entry)` and
`entries(race_id=None)`. Getters raise `NotFound` for an unknown key. `clubs()`
is sorted by code, `runners()` by id, `races()` by id. `entries()` returns
entries in the order they were added.

A `JsonStore` writes its file after every change. A `JsonStore` opened again on
the same path holds everything the store held. A file that is not a valid store
raises `StorageError`.

## raceday.results

`rank(store, race_id) -> list[Placing]`: the result list of a race, see
`results.md`.

## raceday.reports

`category_winners(store, race_id) -> dict` and `race_report(store, race_id) ->
str`, see `reports.md`.

## raceday.records

`Record(category, seconds, runner_id, race_id)`, frozen, and
`course_records(store, race_name) -> dict`, see `records.md`.

## raceday.importer

`import_entries(desk, text) -> list[Entry]`, see `import.md`.

## raceday.service

`RaceDesk(store, clock)` with:

- `add_club(club) -> Club`
- `register(runner) -> Runner`
- `add_race(race) -> Race`
- `enter(race_id, runner_id) -> Entry`
- `withdraw(race_id, runner_id) -> Entry`
- `record_finish(race_id, runner_id, time, penalty_seconds=0) -> Entry`.
  `time` is a whole number of seconds or text that `parse_time` reads.
- `record_dnf(race_id, runner_id) -> Entry`
- `disqualify(race_id, runner_id) -> Entry`
- `results(race_id) -> list[Placing]`
- `summary(race_id) -> dict`: the number of entries with each status, with a
  key for every status.

## raceday.cli

`main(argv=None, out=None, err=None) -> int`. `out` and `err` are text streams.
