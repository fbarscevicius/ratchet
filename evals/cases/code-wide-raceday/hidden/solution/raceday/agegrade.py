"""Age grading, as docs/age-grading.md describes."""

from dataclasses import dataclass

from .categories import age_on
from .errors import ValidationError
from .money import round_half_even
from .results import rank, shared_positions

STANDARDS = {
    5000: {"M": 769, "F": 857},
    10000: {"M": 1603, "F": 1771},
    21097: {"M": 3505, "F": 3923},
}

# (lowest age in the band, men, women), factors in ten-thousandths.
FACTORS = (
    (0, 10000, 10000),
    (35, 9900, 9850),
    (40, 9650, 9600),
    (45, 9400, 9350),
    (50, 9150, 9050),
    (55, 8900, 8750),
    (60, 8600, 8450),
    (65, 8300, 8100),
    (70, 7900, 7700),
)


@dataclass(frozen=True)
class GradedRow:
    position: int
    runner_id: str
    seconds: int
    graded_seconds: int
    grade: int


def age_factor(sex, age):
    if sex not in ("M", "F"):
        raise ValidationError(f"unknown sex: {sex!r}")
    if age < 0:
        raise ValidationError(f"bad age: {age!r}")
    factor = None
    for lowest, men, women in FACTORS:
        if age >= lowest:
            factor = men if sex == "M" else women
    return factor


def graded_seconds(seconds, sex, age):
    return round_half_even(seconds * age_factor(sex, age), 10000)


def _standard(distance_m, sex):
    if distance_m not in STANDARDS:
        raise ValidationError(f"no standard for {distance_m} m")
    return STANDARDS[distance_m][sex]


def age_grade(seconds, sex, age, distance_m):
    graded = graded_seconds(seconds, sex, age)
    return round_half_even(_standard(distance_m, sex) * 10000, graded)


def graded_results(store, race_id):
    race = store.get_race(race_id)
    if race.distance_m not in STANDARDS:
        raise ValidationError(f"no standard for {race.distance_m} m")
    rows = []
    for placing in rank(store, race_id):
        runner = store.get_runner(placing.runner_id)
        age = age_on(runner.born_on, race.held_on)
        graded = graded_seconds(placing.seconds, runner.sex, age)
        grade = round_half_even(_standard(race.distance_m, runner.sex) * 10000, graded)
        rows.append((placing.runner_id, placing.seconds, graded, grade))
    rows.sort(key=lambda row: -row[3])
    positions = shared_positions([row[3] for row in rows])
    return [GradedRow(position, *row) for position, row in zip(positions, rows)]
