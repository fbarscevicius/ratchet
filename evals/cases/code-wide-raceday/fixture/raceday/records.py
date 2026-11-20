"""Course records: the best result time in each category on one course."""

from dataclasses import dataclass

from .results import rank


@dataclass(frozen=True)
class Record:
    category: str
    seconds: int
    runner_id: str
    race_id: str


def course_records(store, race_name):
    """Category code -> Record, over every race with this name, categories in code order."""
    races = sorted((r for r in store.races() if r.name == race_name), key=lambda r: (r.held_on, r.id))
    best = {}
    for race in races:
        for placing in rank(store, race.id):
            current = best.get(placing.category)
            if current is None or placing.seconds < current.seconds:
                best[placing.category] = Record(placing.category, placing.seconds, placing.runner_id, race.id)
    return {code: best[code] for code in sorted(best)}
