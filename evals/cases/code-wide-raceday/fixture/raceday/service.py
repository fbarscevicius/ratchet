"""RaceDesk: the operations the race secretary uses."""

import re
from dataclasses import replace

from .categories import age_on
from .errors import NotFound, ValidationError
from .models import SEXES, STATUSES, Entry
from .results import rank
from .timefmt import parse_time

CLUB_CODE = re.compile(r"[A-Z]{2,6}")
MIN_AGE = 16


class RaceDesk:
    """Clubs, runners, races, entries and results over one store."""

    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    # set-up
    def add_club(self, club):
        if not isinstance(club.code, str) or not CLUB_CODE.fullmatch(club.code):
            raise ValidationError(f"bad club code: {club.code!r}")
        return self.store.add_club(club)

    def register(self, runner):
        if not runner.id or not str(runner.id).strip():
            raise ValidationError("runner id is empty")
        if not runner.name or not str(runner.name).strip():
            raise ValidationError("runner name is empty")
        if runner.sex not in SEXES:
            raise ValidationError(f"unknown sex: {runner.sex!r}")
        return self.store.add_runner(runner)

    def add_race(self, race):
        if race.distance_m <= 0:
            raise ValidationError("distance must be above 0")
        if race.fee_pence < 0:
            raise ValidationError("fee must not be below 0")
        if race.entry_closes > race.held_on:
            raise ValidationError("entries close after the race")
        return self.store.add_race(race)

    # entries
    def enter(self, race_id, runner_id):
        race = self.store.get_race(race_id)
        runner = self.store.get_runner(runner_id)
        try:
            self.store.get_entry(race_id, runner_id)
        except NotFound:
            pass
        else:
            raise ValidationError(f"{runner_id} is already entered in {race_id}")
        today = self.clock.today()
        if race.held_on < today:
            raise ValidationError(f"race {race_id} is over")
        if age_on(runner.born_on, race.held_on) < MIN_AGE:
            raise ValidationError(f"{runner_id} is under {MIN_AGE} on race day")
        return self.store.add_entry(Entry(race_id, runner_id, today))

    def _move(self, race_id, runner_id, allowed, status, **changes):
        entry = self.store.get_entry(race_id, runner_id)
        if entry.status not in allowed:
            raise ValidationError(f"cannot set {status} on an entry that is {entry.status}")
        return self.store.update_entry(replace(entry, status=status, **changes))

    def withdraw(self, race_id, runner_id):
        return self._move(race_id, runner_id, ("entered",), "withdrawn")

    def record_finish(self, race_id, runner_id, time, penalty_seconds=0):
        seconds = parse_time(time) if isinstance(time, str) else time
        if isinstance(seconds, bool) or not isinstance(seconds, int) or seconds <= 0:
            raise ValidationError(f"bad time: {time!r}")
        if isinstance(penalty_seconds, bool) or not isinstance(penalty_seconds, int) or penalty_seconds < 0:
            raise ValidationError(f"bad penalty: {penalty_seconds!r}")
        return self._move(race_id, runner_id, ("entered", "finished"), "finished",
                          seconds=seconds, penalty_seconds=penalty_seconds)

    def record_dnf(self, race_id, runner_id):
        return self._move(race_id, runner_id, ("entered",), "dnf")

    def disqualify(self, race_id, runner_id):
        return self._move(race_id, runner_id, ("finished",), "dq")

    # results
    def results(self, race_id):
        return rank(self.store, race_id)

    def summary(self, race_id):
        self.store.get_race(race_id)
        counts = {status: 0 for status in STATUSES}
        for entry in self.store.entries(race_id):
            counts[entry.status] += 1
        return counts
