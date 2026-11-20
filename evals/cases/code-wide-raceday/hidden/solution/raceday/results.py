"""The result list of a race."""

from .categories import category_of
from .models import Placing


def shared_positions(times):
    """Positions for times already in order: equal neighbours share, the next skips (1, 2, 2, 4)."""
    positions = []
    for index, value in enumerate(times):
        if index and value == times[index - 1]:
            positions.append(positions[-1])
        else:
            positions.append(index + 1)
    return positions


def rank(store, race_id):
    """One Placing per finished entry, fastest first."""
    race = store.get_race(race_id)
    finishers = [e for e in store.entries(race_id) if e.status == "finished"]
    finishers.sort(key=lambda e: (e.seconds + e.penalty_seconds, e.runner_id))
    positions = shared_positions([e.seconds + e.penalty_seconds for e in finishers])

    rows = []
    for entry, position in zip(finishers, positions):
        runner = store.get_runner(entry.runner_id)
        total = entry.seconds + entry.penalty_seconds
        rows.append((entry, position, total, category_of(runner, race)))

    by_category = {}
    for entry, _, total, category in rows:
        by_category.setdefault(category, []).append(total)
    category_positions = {category: shared_positions(times) for category, times in by_category.items()}

    placings = []
    seen = {}
    for entry, position, total, category in rows:
        index = seen.get(category, 0)
        seen[category] = index + 1
        placings.append(Placing(position, entry.runner_id, entry.bib, total, category,
                                category_positions[category][index]))
    return placings
