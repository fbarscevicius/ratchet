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


def by_shape(rows):
    """Pass rate, mean cost and mean duration per shape."""
    result = {}
    for shape in sorted({r["shape"] for r in rows}):
        group = [r for r in rows if r["shape"] == shape]
        result[shape] = {
            "runs": len(group),
            "score": mean([1.0 if r["passed"] else 0.0 for r in group]),
            "cost_usd": mean([r["cost_usd"] for r in group if r["cost_usd"] is not None]),
            "duration_s": mean([r["duration_s"] for r in group]),
        }
    return result


def noise_floor(rows_a, rows_b):
    """Gap in score and relative cost between two batches of the same version."""
    a, b = by_shape(rows_a), by_shape(rows_b)
    floor = {}
    for shape in sorted(set(a) & set(b)):
        cost_a, cost_b = a[shape]["cost_usd"], b[shape]["cost_usd"]
        known = cost_a is not None and cost_b is not None and max(cost_a, cost_b) > 0
        floor[shape] = {
            "score": abs(a[shape]["score"] - b[shape]["score"]),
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


def main():
    mode, files = sys.argv[1], sys.argv[2:]
    if mode == "report":
        rows = load(files[0])
        stats = by_shape(rows)
        print(table(["shape", "runs", "score", "cost per run", "seconds per run"],
                    [[s, v["runs"], fmt(v["score"]), fmt(v["cost_usd"]), fmt(v["duration_s"], 0)]
                     for s, v in stats.items()]))
        known = [r["cost_usd"] for r in rows if r["cost_usd"] is not None]
        print(f"\nruns: {len(rows)}, total cost: {sum(known):.2f}, runs with unknown cost: {len(rows) - len(known)}")
    elif mode == "floor":
        floor = noise_floor(load(files[0]), load(files[1]))
        print(table(["shape", "score floor", "relative cost floor"],
                    [[s, fmt(v["score"]), fmt(v["cost_rel"])] for s, v in floor.items()]))
    else:
        sys.exit("usage: summarize.py report FILE | floor FILE_A FILE_B")


if __name__ == "__main__":
    main()
