"""Race reports for the league newsletter."""

from .results import rank
from .timefmt import format_time


def category_winners(store, race_id):
    """Category code -> runner ids with category position 1, categories in code order."""
    winners = {}
    for placing in rank(store, race_id):
        if placing.category_position == 1:
            winners.setdefault(placing.category, []).append(placing.runner_id)
    return {code: winners[code] for code in sorted(winners)}


def race_report(store, race_id):
    """A short plain-text report of one race."""
    race = store.get_race(race_id)
    entries = store.entries(race_id)
    counts = {}
    for entry in entries:
        counts[entry.status] = counts.get(entry.status, 0) + 1
    placings = rank(store, race_id)
    times = {p.runner_id: p.seconds for p in placings}
    lines = [
        f"{race.name}, {race.held_on.isoformat()}, {race.distance_m} m",
        f"Entries: {len(entries)} (withdrawn {counts.get('withdrawn', 0)})",
        f"Finishers: {counts.get('finished', 0)}, DNF: {counts.get('dnf', 0)}, DQ: {counts.get('dq', 0)}",
    ]
    winners = category_winners(store, race_id)
    if winners:
        lines.append("Winners:")
        for code, runner_ids in winners.items():
            for runner_id in runner_ids:
                runner = store.get_runner(runner_id)
                lines.append(f"  {code} {runner.name} {format_time(times[runner_id])}")
    return "\n".join(lines) + "\n"
