# Clubs, runners, races and entries

## Clubs

A club has a code, a name and an `affiliated` flag. The code is two to six
capital letters, for example `TSR` for Tarnside Striders. `affiliated` is true
when the club is affiliated to the national governing body. `RaceDesk.add_club`
refuses a code of another form, and a code that is already in use, with
`ValidationError`.

## Runners

A runner has an id, a name, a date of birth (`born_on`), a sex (`"M"` or
`"F"`) and a club. `club` holds the club code exactly as the runner wrote it on
the registration form, or `None` for a runner who named no club. It is not
checked against the clubs in the store when the runner registers. How a
runner's `club` is matched to a club is set out in `shared-rules.md`.

`RaceDesk.register` refuses an empty id, an empty name, a sex other than `"M"`
or `"F"`, and an id that is already in use, with `ValidationError`.

## Races

A race has an id, a name, the date it is held (`held_on`), its distance in
metres (`distance_m`), its entry fee in pence (`fee_pence`) and the last day of
normal entry (`entry_closes`). `RaceDesk.add_race` refuses a distance that is
not above 0, a fee below 0, a closing date after the race date, and an id that
is already in use, with `ValidationError`.

## Entries

An entry joins a runner to a race. `RaceDesk.enter(race_id, runner_id)` makes
an entry with `entered_on` set to today and status `entered`, and no bib.

Entry is refused with `ValidationError` when:

- the runner already has an entry for the race, whatever its status;
- the race was held before today;
- the runner is younger than 15 on the day the race is held (age on race day
  is defined in `categories.md`). A runner who is 15 or older on race day may
  enter.

Entries made after `entry_closes`, up to and including race day, are accepted.
They are late entries; see `fees.md`.

An unknown race or runner raises `NotFound`.

## Entry status

| Status | Meaning | Set by |
| --- | --- | --- |
| `entered` | entered, no result yet | `enter` |
| `withdrawn` | the runner withdrew before the start | `withdraw` |
| `finished` | finished, with a recorded time | `record_finish` |
| `dnf` | started but did not finish | `record_dnf` |
| `dq` | finished but was disqualified | `disqualify` |

- `withdraw` and `record_dnf` accept only an entry with status `entered`.
- `record_finish` accepts an entry with status `entered` or `finished`; a
  second call replaces the recorded time and penalty.
- `disqualify` accepts only an entry with status `finished`. The entry keeps its
  recorded time.

Any other change of status is refused with `ValidationError`.
