"""Summarise eval result files per work shape and compute the noise floor."""
import json
import sys
from pathlib import Path


def load(path):
    """Read a result file into a list of rows."""
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def mean(values):
    """Mean of a list, or None when it is empty."""
    return sum(values) / len(values) if values else None


def row_score(r):
    """Partial score of a row; older rows without one count as pass or fail."""
    return r["score"] if "score" in r else (1.0 if r["passed"] else 0.0)


def by_case(rows):
    """Runs, passes, mean partial score and mean cost per case."""
    result = {}
    for case in sorted({r["case"] for r in rows}):
        group = [r for r in rows if r["case"] == case]
        result[case] = {
            "runs": len(group),
            "passes": sum(r["passed"] for r in group),
            "partial": mean([row_score(r) for r in group]),
            "cost_usd": mean([r["cost_usd"] for r in group if r["cost_usd"] is not None]),
        }
    return result


def by_shape(rows):
    """Pass rate, mean partial score, mean cost and mean duration per shape."""
    result = {}
    for shape in sorted({r["shape"] for r in rows}):
        group = [r for r in rows if r["shape"] == shape]
        result[shape] = {
            "runs": len(group),
            "costed": sum(r["cost_usd"] is not None for r in group),
            "score": mean([1.0 if r["passed"] else 0.0 for r in group]),
            "partial": mean([row_score(r) for r in group]),
            "cost_usd": mean([r["cost_usd"] for r in group if r["cost_usd"] is not None]),
            "duration_s": mean([r["duration_s"] for r in group]),
        }
    return result


def noise_floor(rows_a, rows_b):
    """Gap in score and relative cost between two batches of the same version."""
    a, b = by_shape(rows_a), by_shape(rows_b)
    if set(a) != set(b):
        raise ValueError(f"shapes in only one batch: {', '.join(sorted(set(a) ^ set(b)))}")
    floor = {}
    for shape in sorted(a):
        cost_a, cost_b = a[shape]["cost_usd"], b[shape]["cost_usd"]
        known = cost_a is not None and cost_b is not None and max(cost_a, cost_b) > 0
        floor[shape] = {
            "runs_a": a[shape]["runs"],
            "runs_b": b[shape]["runs"],
            "costed_a": a[shape]["costed"],
            "costed_b": b[shape]["costed"],
            "score": abs(a[shape]["score"] - b[shape]["score"]),
            "partial": abs(a[shape]["partial"] - b[shape]["partial"]),
            "cost_rel": abs(cost_a - cost_b) / max(cost_a, cost_b) if known else None,
        }
    return floor


def table(header, rows):
    """Render a markdown table."""
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def fmt(value, digits=2):
    """Format a number, or a dash for None."""
    return "-" if value is None else f"{value:.{digits}f}"


USAGE = "usage: summarize.py report FILE | floor FILE_A FILE_B"


def fail(message):
    """Print a message to stderr and exit 1."""
    print(message, file=sys.stderr)
    sys.exit(1)


def main():
    args = sys.argv[1:]
    arity = {"report": 1, "floor": 2}
    if not args or args[0] not in arity or len(args) != arity[args[0]] + 1:
        fail(USAGE)
    mode, files = args[0], args[1:]
    if mode == "report":
        rows = load(files[0])
        stats = by_shape(rows)
        print(table(["shape", "runs", "costed runs", "score", "partial", "cost per run", "seconds per run"],
                    [[s, v["runs"], v["costed"], fmt(v["score"]), fmt(v["partial"]), fmt(v["cost_usd"]), fmt(v["duration_s"], 0)]
                     for s, v in stats.items()]))
        print()
        print(table(["case", "runs", "passes", "partial", "cost per run"],
                    [[c, v["runs"], v["passes"], fmt(v["partial"]), fmt(v["cost_usd"])]
                     for c, v in by_case(rows).items()]))
        known = [r["cost_usd"] for r in rows if r["cost_usd"] is not None]
        print(f"\nruns: {len(rows)}, total cost: {sum(known):.2f}, runs with unknown cost: {len(rows) - len(known)}")
    else:
        try:
            floor = noise_floor(load(files[0]), load(files[1]))
        except ValueError as exc:
            fail(str(exc))
        print(table(["shape", "runs A", "runs B", "costed A", "costed B", "score floor", "partial floor", "relative cost floor"],
                    [[s, v["runs_a"], v["runs_b"], v["costed_a"], v["costed_b"], fmt(v["score"]), fmt(v["partial"]), fmt(v["cost_rel"])]
                     for s, v in floor.items()]))


if __name__ == "__main__":
    main()
