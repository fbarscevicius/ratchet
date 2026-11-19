"""Entry fees and race takings, as docs/fees.md describes."""

from dataclasses import dataclass

from .categories import age_on
from .clubs import club_of
from .money import round_half_even

LEVY_PENCE = 200
LATE_PENCE = 300
JUNIOR_UNDER = 18


@dataclass(frozen=True)
class Fee:
    base_pence: int
    levy_pence: int
    late_pence: int
    total_pence: int


def _fee(store, race, entry):
    if entry.status == "withdrawn":
        return Fee(0, 0, 0, 0)
    runner = store.get_runner(entry.runner_id)
    junior = age_on(runner.born_on, race.held_on) < JUNIOR_UNDER
    base = round_half_even(race.fee_pence, 2) if junior else race.fee_pence
    club = club_of(store, runner)
    levy = 0 if junior or (club is not None and club.affiliated) else LEVY_PENCE
    late = LATE_PENCE if entry.entered_on > race.entry_closes else 0
    return Fee(base, levy, late, base + levy + late)


def entry_fee(store, race_id, runner_id):
    race = store.get_race(race_id)
    store.get_runner(runner_id)
    return _fee(store, race, store.get_entry(race_id, runner_id))


def takings(store, race_id):
    race = store.get_race(race_id)
    fees = [_fee(store, race, e) for e in store.entries(race_id) if e.status != "withdrawn"]
    return Fee(sum(f.base_pence for f in fees), sum(f.levy_pence for f in fees),
               sum(f.late_pence for f in fees), sum(f.total_pence for f in fees))
