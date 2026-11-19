"""League series standings, as docs/series.md describes."""

from dataclasses import dataclass

from .errors import ValidationError
from .results import rank, shared_positions

COUNTING = 4
QUALIFYING = 3


@dataclass(frozen=True)
class Standing:
    position: int
    runner_id: str
    points: int
    races: int


def _check_sex(sex):
    if sex not in ("M", "F"):
        raise ValidationError(f"unknown sex: {sex!r}")


def race_points(store, race_id, sex):
    _check_sex(sex)
    placings = [p for p in rank(store, race_id) if store.get_runner(p.runner_id).sex == sex]
    positions = shared_positions([p.seconds for p in placings])
    return {p.runner_id: max(101 - position, 1) for p, position in zip(placings, positions)}


def series_standings(store, race_ids, sex):
    _check_sex(sex)
    scores = {}
    for race_id in race_ids:
        for runner_id, points in race_points(store, race_id, sex).items():
            scores.setdefault(runner_id, []).append(points)
    rows = []
    for runner_id, points in scores.items():
        if len(points) < QUALIFYING:
            continue
        best = sorted(points, reverse=True)
        rows.append((-sum(best[:COUNTING]), -best[0], runner_id, len(points)))
    rows.sort()
    standings = []
    for index, (score, top, runner_id, races) in enumerate(rows):
        if index and rows[index - 1][:2] == (score, top):
            position = standings[-1].position
        else:
            position = index + 1
        standings.append(Standing(position, runner_id, -score, races))
    return standings
