"""Importing entries from the online entry form's CSV download."""

import csv
import io
from datetime import date

from .errors import NotFound, RaceError, ValidationError
from .models import Runner

COLUMNS = ["race", "id", "name", "born_on", "sex", "club"]


def _runner(row, line_no):
    try:
        born_on = date.fromisoformat(row["born_on"].strip())
    except ValueError:
        raise ValidationError(f"line {line_no}: bad date of birth {row['born_on']!r}") from None
    club = row["club"] if row["club"].strip() else None
    return Runner(row["id"].strip(), row["name"].strip(), born_on, row["sex"].strip().upper(), club)


def import_entries(desk, text):
    """Register new runners and enter every row; return the entries made.

    Every row is checked before anything is stored. Any bad row raises ValidationError naming
    its line, and nothing is stored.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != COLUMNS:
        raise ValidationError(f"header must be {','.join(COLUMNS)}")
    rows = []
    seen = set()
    for line_no, row in enumerate(reader, start=2):
        if None in row or any(value is None for value in row.values()):
            raise ValidationError(f"line {line_no}: wrong number of fields")
        runner = _runner(row, line_no)
        race_id = row["race"].strip()
        try:
            desk.store.get_race(race_id)
        except NotFound:
            raise ValidationError(f"line {line_no}: unknown race {race_id!r}") from None
        if (race_id, runner.id) in seen:
            raise ValidationError(f"line {line_no}: {runner.id} appears twice for {race_id}")
        seen.add((race_id, runner.id))
        rows.append((line_no, race_id, runner))

    made = []
    for line_no, race_id, runner in rows:
        try:
            try:
                desk.store.get_runner(runner.id)
            except NotFound:
                desk.register(runner)
            made.append(desk.enter(race_id, runner.id))
        except RaceError as exc:
            raise ValidationError(f"line {line_no}: {exc}") from None
    return made
