"""Check that each eval case is well formed and that its check is sound."""
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

import runner

SHAPES = {"code", "data", "research", "document"}
REQUIRED = ["case.json", "prompt.md", "fixture", "hidden/check.py", "hidden/solution"]
KEYS = ["shape", "max_budget_usd", "max_turns", "timeout_seconds"]
LIMITS = ["max_budget_usd", "max_turns", "timeout_seconds"]


def check_copy(case_dir, overlay=None):
    """Run the hidden check on a fixture copy, with overlay copied over it; return runner.run_check's result."""
    with tempfile.TemporaryDirectory(prefix="ratchet-validate-") as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(case_dir / "fixture", work)
        if overlay:
            shutil.copytree(overlay, work, dirs_exist_ok=True)
        return runner.run_check(case_dir / "hidden" / "check.py", work)


def unreadable_score(stdout):
    """True when a line starting with SCORE cannot be read by runner.parse_score."""
    return any(line.lstrip().startswith("SCORE") and runner.parse_score(line) is None
               for line in stdout.splitlines())


def validate_case(case_dir):
    """Return a list of problems; an empty list means the case is sound."""
    missing = [f"missing {name}" for name in REQUIRED if not (case_dir / name).exists()]
    if missing:
        return missing
    not_dirs = [f"{name} is not a directory" for name in ("fixture", "hidden/solution")
                if not (case_dir / name).is_dir()]
    if not_dirs:
        return not_dirs
    try:
        meta = json.loads((case_dir / "case.json").read_text())
    except ValueError:
        return ["case.json is not valid JSON"]
    if not isinstance(meta, dict):
        return ["case.json is not valid JSON"]
    problems = []
    problems += [f"case.json lacks {key}" for key in KEYS if key not in meta]
    if meta.get("shape") not in SHAPES:
        problems.append(f"unknown shape: {meta.get('shape')}")
    for key in LIMITS:
        value = meta.get(key)
        if key in meta and (isinstance(value, bool) or not isinstance(value, (int, float))
                            or not math.isfinite(value) or value <= 0):
            problems.append(f"{key} must be a positive number")
    turns = meta.get("max_turns")
    if "max_turns" in meta and (isinstance(turns, bool) or not isinstance(turns, int)):
        problems.append("max_turns must be an integer")
    prompt = (case_dir / "prompt.md").read_text().lower()
    if "hidden/" in prompt or "hidden\\" in prompt:
        problems.append("prompt mentions hidden")
    outcome, fixture_out, detail = check_copy(case_dir)
    if outcome == "pass":
        problems.append("check passes on the untouched fixture")
    elif outcome == "broken":
        problems.append(f"check is broken on the untouched fixture: {detail}")
    outcome, solution_out, detail = check_copy(case_dir, overlay=case_dir / "hidden" / "solution")
    if outcome == "fail":
        problems.append("check fails on the reference solution")
    elif outcome == "broken":
        problems.append(f"check is broken on the reference solution: {detail}")
    if unreadable_score(fixture_out) or unreadable_score(solution_out):
        problems.append("check prints an unreadable SCORE line")
    return problems


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "evals" / "cases"
    if not root.is_dir():
        print(f"cases directory not found: {root}")
        sys.exit(1)
    cases = sorted(d for d in root.iterdir() if d.is_dir())
    if not cases:
        print(f"no cases found in {root}")
        sys.exit(1)
    failed = False
    for case_dir in cases:
        problems = validate_case(case_dir)
        print(f"{case_dir.name}: {'ok' if not problems else '; '.join(problems)}")
        failed = failed or bool(problems)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
