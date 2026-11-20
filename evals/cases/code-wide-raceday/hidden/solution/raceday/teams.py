"""Club team scoring, as docs/teams.md describes."""

from dataclasses import dataclass

from .clubs import club_of
from .errors import ValidationError
from .results import rank

SCORERS = {"M": 4, "F": 3}


@dataclass(frozen=True)
class TeamResult:
    position: int
    club: str
    team: str
    points: int
    scorers: tuple


def team_results(store, race_id, sex):
    if sex not in SCORERS:
        raise ValidationError(f"unknown sex: {sex!r}")
    size = SCORERS[sex]
    members = {}
    for placing in rank(store, race_id):
        runner = store.get_runner(placing.runner_id)
        if runner.sex != sex:
            continue
        club = club_of(store, runner)
        if club is not None:
            members.setdefault(club.code, []).append(placing)

    teams = []
    for code, placings in members.items():
        for index, letter in enumerate("AB"):
            scorers = placings[index * size:(index + 1) * size]
            if len(scorers) == size:
                points = sum(p.position for p in scorers)
                teams.append((points, scorers[-1].position, code, letter,
                              tuple(p.runner_id for p in scorers)))
    teams.sort()

    results = []
    for index, (points, last, code, letter, scorers) in enumerate(teams):
        if index and teams[index - 1][:2] == (points, last):
            position = results[-1].position
        else:
            position = index + 1
        results.append(TeamResult(position, code, letter, points, scorers))
    return results
