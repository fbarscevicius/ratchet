"""Summarise eval result files per work shape, compute the noise floor and compare two arms."""
import json
import sys
from fnmatch import fnmatch
from math import comb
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


def is_broken(r):
    """Whether the row's check itself failed, so the run says nothing about the model."""
    output = r.get("check_output") or ""
    return output.startswith("check_error") or output == "check_timeout"


def stats(group):
    """Runs, passes, mean partial score, mean cost, mean duration and broken checks of a group of rows."""
    return {
        "runs": len(group),
        "passes": sum(r["passed"] for r in group),
        "partial": mean([row_score(r) for r in group]),
        "cost_usd": mean([r["cost_usd"] for r in group if r["cost_usd"] is not None]),
        "duration_s": mean([r["duration_s"] for r in group]),
        "broken": sum(is_broken(r) for r in group),
    }


def by_case(rows):
    """Stats per case."""
    return {case: stats([r for r in rows if r["case"] == case]) for case in sorted({r["case"] for r in rows})}


def compare(rows_a, rows_b, cases=None):
    """Stats of two arms per case and pooled, with a one-sided Fisher test that B passes more often."""
    if cases is not None:
        rows_a = [r for r in rows_a if fnmatch(r["case"], cases)]
        rows_b = [r for r in rows_b if fnmatch(r["case"], cases)]
    a, b = by_case(rows_a), by_case(rows_b)
    if set(a) != set(b):
        raise ValueError(f"cases in only one arm: {', '.join(sorted(set(a) ^ set(b)))}")
    pooled_a, pooled_b = stats(rows_a), stats(rows_b)
    return {
        "cases": {case: {"a": a[case], "b": b[case]} for case in a},
        "pooled": {"a": pooled_a, "b": pooled_b,
                   "fisher_p": fisher_one_sided(pooled_a["passes"], pooled_a["runs"], pooled_b["passes"], pooled_b["runs"])},
    }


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
            "broken": sum(is_broken(r) for r in group),
        }
    return result


def noise_floor(rows_a, rows_b):
    """Gap in score and relative cost between two batches of the same version."""
    a, b = by_shape(rows_a), by_shape(rows_b)
    if set(a) != set(b):
        raise ValueError(f"shapes in only one batch: {', '.join(sorted(set(a) ^ set(b)))}")
    cases_a, cases_b = {r["case"] for r in rows_a}, {r["case"] for r in rows_b}
    if cases_a != cases_b:
        raise ValueError(f"cases in only one batch: {', '.join(sorted(cases_a ^ cases_b))}")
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


def fisher_one_sided(pass_a, n_a, pass_b, n_b):
    """Fisher's exact test: chance arm B has at least pass_b passes if the arms do not differ."""
    total = pass_a + pass_b
    tail = sum(comb(n_b, k) * comb(n_a, total - k) for k in range(pass_b, min(n_b, total) + 1))
    return tail / comb(n_a + n_b, total)


def table(header, rows):
    """Render a markdown table."""
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def fmt(value, digits=2):
    """Format a number, or a dash for None."""
    return "-" if value is None else f"{value:.{digits}f}"


USAGE = "usage: summarize.py report FILE | floor FILE_A FILE_B | compare FILE_A FILE_B [--cases GLOB]"


def fail(message):
    """Print a message to stderr and exit 1."""
    print(message, file=sys.stderr)
    sys.exit(1)


def main():
    args = sys.argv[1:]
    glob = None
    if args[:1] == ["compare"] and len(args) == 5 and args[3] == "--cases":
        args, glob = args[:3], args[4]
    arity = {"report": 1, "floor": 2, "compare": 2}
    if not args or args[0] not in arity or len(args) != arity[args[0]] + 1:
        fail(USAGE)
    mode, files = args[0], args[1:]
    if mode == "compare":
        rows_a, rows_b = ([r for path in arg.split(",") for r in load(path)] for arg in files)
        try:
            result = compare(rows_a, rows_b, cases=glob)
        except ValueError as exc:
            fail(str(exc))
        pooled = result["pooled"]
        header = ["case"] + [f"{col} {arm}" for arm in "AB" for col in ["runs", "passes", "partial", "cost per run"]]
        print(table(header, [[c] + [cell for v in (pair["a"], pair["b"])
                                    for cell in (v["runs"], v["passes"], fmt(v["partial"]), fmt(v["cost_usd"]))]
                             for c, pair in [*result["cases"].items(), ("pooled", pooled)]]))
        print(f"\nfisher p: {pooled['fisher_p']:.4f}")
        print(f"broken checks: A {pooled['a']['broken']}, B {pooled['b']['broken']}")
    elif mode == "report":
        rows = load(files[0])
        shapes = by_shape(rows)
        print(table(["shape", "runs", "costed runs", "score", "partial", "cost per run", "seconds per run", "broken"],
                    [[s, v["runs"], v["costed"], fmt(v["score"]), fmt(v["partial"]), fmt(v["cost_usd"]), fmt(v["duration_s"], 0), v["broken"]]
                     for s, v in shapes.items()]))
        print()
        print(table(["case", "runs", "passes", "partial", "cost per run", "broken"],
                    [[c, v["runs"], v["passes"], fmt(v["partial"]), fmt(v["cost_usd"]), v["broken"]]
                     for c, v in by_case(rows).items()]))
        known = [r["cost_usd"] for r in rows if r["cost_usd"] is not None]
        total = f"{sum(known):.2f}" if known else "unknown"
        print(f"\nruns: {len(rows)}, total cost: {total}, runs with unknown cost: {len(rows) - len(known)}")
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
