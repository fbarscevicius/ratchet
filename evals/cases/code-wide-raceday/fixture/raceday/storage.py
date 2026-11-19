"""Stores: one in memory, one backed by a JSON file."""

import copy
import json
import os
from dataclasses import asdict
from datetime import date

from .errors import NotFound, StorageError, ValidationError
from .models import Club, Entry, Race, Runner


class InMemoryStore:
    """Holds clubs, runners, races and entries. Returns copies, never live records."""

    def __init__(self):
        self._clubs = {}
        self._runners = {}
        self._races = {}
        self._entries = {}

    def _changed(self):
        """Hook for stores that persist."""

    # clubs
    def add_club(self, club):
        if club.code in self._clubs:
            raise ValidationError(f"club exists: {club.code}")
        self._clubs[club.code] = club
        self._changed()
        return club

    def get_club(self, code):
        try:
            return self._clubs[code]
        except KeyError:
            raise NotFound(f"no club {code!r}") from None

    def clubs(self):
        return [self._clubs[code] for code in sorted(self._clubs)]

    # runners
    def add_runner(self, runner):
        if runner.id in self._runners:
            raise ValidationError(f"runner exists: {runner.id}")
        self._runners[runner.id] = runner
        self._changed()
        return runner

    def get_runner(self, runner_id):
        try:
            return self._runners[runner_id]
        except KeyError:
            raise NotFound(f"no runner {runner_id!r}") from None

    def runners(self):
        return [self._runners[key] for key in sorted(self._runners)]

    # races
    def add_race(self, race):
        if race.id in self._races:
            raise ValidationError(f"race exists: {race.id}")
        self._races[race.id] = race
        self._changed()
        return race

    def get_race(self, race_id):
        try:
            return self._races[race_id]
        except KeyError:
            raise NotFound(f"no race {race_id!r}") from None

    def races(self):
        return [self._races[key] for key in sorted(self._races)]

    # entries
    def add_entry(self, entry):
        key = (entry.race_id, entry.runner_id)
        if key in self._entries:
            raise ValidationError(f"already entered: {entry.runner_id} in {entry.race_id}")
        self._entries[key] = copy.copy(entry)
        self._changed()
        return copy.copy(entry)

    def get_entry(self, race_id, runner_id):
        try:
            return copy.copy(self._entries[(race_id, runner_id)])
        except KeyError:
            raise NotFound(f"no entry for {runner_id!r} in {race_id!r}") from None

    def update_entry(self, entry):
        key = (entry.race_id, entry.runner_id)
        if key not in self._entries:
            raise NotFound(f"no entry for {entry.runner_id!r} in {entry.race_id!r}")
        self._entries[key] = copy.copy(entry)
        self._changed()
        return copy.copy(entry)

    def entries(self, race_id=None):
        return [copy.copy(e) for e in self._entries.values() if race_id is None or e.race_id == race_id]


def _day(text):
    return None if text is None else date.fromisoformat(text)


def _text(day):
    return None if day is None else day.isoformat()


class JsonStore(InMemoryStore):
    """An InMemoryStore that writes its JSON file after every change."""

    def __init__(self, path):
        super().__init__()
        self.path = str(path)
        if os.path.exists(self.path):
            self._load()

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as handle:
                data = json.load(handle)
            for row in data["clubs"]:
                club = Club(row["code"], row["name"], bool(row["affiliated"]))
                self._clubs[club.code] = club
            for row in data["runners"]:
                runner = Runner(row["id"], row["name"], _day(row["born_on"]), row["sex"], row["club"])
                self._runners[runner.id] = runner
            for row in data["races"]:
                race = Race(row["id"], row["name"], _day(row["held_on"]), int(row["distance_m"]),
                            int(row["fee_pence"]), _day(row["entry_closes"]))
                self._races[race.id] = race
            for row in data["entries"]:
                entry = Entry(row["race_id"], row["runner_id"], _day(row["entered_on"]), row["bib"],
                              row["status"], row["seconds"], int(row["penalty_seconds"]))
                self._entries[(entry.race_id, entry.runner_id)] = entry
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise StorageError(f"not a valid store: {self.path}: {exc}") from None

    def _changed(self):
        data = {
            "clubs": [asdict(c) for c in self._clubs.values()],
            "runners": [dict(asdict(r), born_on=_text(r.born_on)) for r in self._runners.values()],
            "races": [dict(asdict(r), held_on=_text(r.held_on), entry_closes=_text(r.entry_closes))
                      for r in self._races.values()],
            "entries": [dict(asdict(e), entered_on=_text(e.entered_on)) for e in self._entries.values()],
        }
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=1)
            os.replace(tmp, self.path)
        except OSError as exc:
            raise StorageError(f"cannot write {self.path}: {exc}") from None
