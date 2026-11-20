"""CSV result and start lists, as docs/export.md describes."""

import csv
import io

from .categories import category_of
from .clubs import club_code, live_entries
from .results import rank
from .timefmt import format_time

RESULT_COLUMNS = ["Pos", "Bib", "Name", "Club", "Category", "Cat Pos", "Time"]
START_COLUMNS = ["Bib", "Name", "Club", "Category"]


def _write(header, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buffer.getvalue()


def _bib(entry_bib):
    return "" if entry_bib is None else str(entry_bib)


def results_csv(store, race_id):
    race = store.get_race(race_id)
    rows = []
    for placing in rank(store, race_id):
        runner = store.get_runner(placing.runner_id)
        rows.append([placing.position, _bib(placing.bib), runner.name, club_code(store, runner),
                     placing.category, placing.category_position, format_time(placing.seconds)])
    for status, mark in (("dnf", "DNF"), ("dq", "DQ")):
        group = []
        for entry in live_entries(store, race_id):
            if entry.status == status:
                runner = store.get_runner(entry.runner_id)
                group.append((runner.name, runner.id, [mark, _bib(entry.bib), runner.name,
                                                       club_code(store, runner), category_of(runner, race), "", ""]))
        rows.extend(row for _, _, row in sorted(group, key=lambda g: (g[0], g[1])))
    return _write(RESULT_COLUMNS, rows)


def start_list_csv(store, race_id):
    race = store.get_race(race_id)
    rows = []
    for entry in live_entries(store, race_id):
        runner = store.get_runner(entry.runner_id)
        key = (0, entry.bib, "", "") if entry.bib is not None else (1, 0, runner.name, runner.id)
        rows.append((key, [_bib(entry.bib), runner.name, club_code(store, runner), category_of(runner, race)]))
    rows.sort(key=lambda r: r[0])
    return _write(START_COLUMNS, [row for _, row in rows])
