"""Hidden check: run the checkpoint tests against the work directory's package.

Usage: python3 -I check.py <workdir>
Prints one FAIL line per failed checkpoint and a final SCORE line.
Exit 0 only when every checkpoint passes.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHECKPOINTS = {
    "cp01": "adjacent_meeting_room",
    "cp02": "buffer_hall_20",
    "cp03": "cancelled_frees_slot",
    "cp04": "opening_hours_local",
    "cp05": "capacity_limit",
    "cp06": "min_notice_24h",
    "cp07": "min_notice_staff_exempt",
    "cp08": "free_slots",
    "cp09": "round_half_up",
    "cp10": "billed_blocks",
    "cp11": "weekend_local_date",
    "cp12": "holiday_weekend",
    "cp13": "extras_priced",
    "cp14": "discount_tier",
    "cp15": "promo_window",
    "cp16": "stack_additive",
    "cp17": "cap_20",
    "cp18": "no_loyalty",
    "cp19": "discount_after_surcharge",
    "cp20": "cancel_full_48",
    "cp21": "cancel_half_rounding",
    "cp22": "cancel_meeting_exception",
    "cp23": "vat_single_rounding",
    "cp24": "catering_zero_rated",
    "cp25": "invoice_number_local_year",
    "cp26": "money_format",
    "cp27": "json_roundtrip",
    "cp28": "cli_quote",
}
TOTAL = len(CHECKPOINTS)
INNER_TIMEOUT = float(os.environ.get("CHECK_TEST_TIMEOUT", "90"))
MARK = "RESULTS:"


def inner(work, tests_dir):
    """Run in a subprocess: execute each test, print a JSON result map."""
    sys.dont_write_bytecode = True
    sys.path.append(work)
    sys.path.append(tests_dir)
    suite = unittest.defaultTestLoader.discover(tests_dir, pattern="test_*.py")
    results = {}
    stack = [suite]
    while stack:
        item = stack.pop()
        if isinstance(item, unittest.TestSuite):
            stack.extend(item)
            continue
        name = item._testMethodName
        if item.__class__.__name__ == "_FailedTest":
            print(MARK + json.dumps({"import_error": str(getattr(item, "_exception", name))[:300]}))
            return 0
        outcome = unittest.TestResult()
        try:
            item.run(outcome)
        except BaseException as exc:  # a test must never take the runner down
            results[name] = f"{type(exc).__name__}: {exc}"[:200]
            continue
        problems = outcome.failures + outcome.errors
        if problems:
            lines = [ln for ln in problems[0][1].splitlines()
                     if ln.strip() and not ln[0].isspace() and not ln.startswith("Traceback")]
            results[name] = (lines[0] if lines else "failed")[:180]
        else:
            results[name] = None
    print(MARK + json.dumps(results))
    return 0


def finish(failures, passed, notes=()):
    for note in notes:
        print(note)
    for cid, message in failures:
        print(f"FAIL {cid}: {message}")
    print(f"SCORE {passed}/{TOTAL}")
    return 0 if passed == TOTAL else 1


def main():
    work = Path(sys.argv[1]).resolve()
    here = Path(__file__).resolve().parent
    tmp = Path(tempfile.mkdtemp(prefix="bookings-hidden-"))
    try:
        tests = tmp / "tests"
        shutil.copytree(here / "tests", tests, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(here / "check.py", tmp / "inner_check.py")
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(tmp / "inner_check.py"), "--inner", str(work), str(tests)],
                cwd=tmp, env=env, capture_output=True, text=True, timeout=INNER_TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            return finish([], 0, [f"FAIL all: tests timed out after {INNER_TIMEOUT:g}s"])
        line = next((l for l in reversed(proc.stdout.splitlines()) if l.startswith(MARK)), None)
        if line is None:
            tail = (proc.stderr.strip().splitlines() or ["no output"])[-1][:150]
            return finish([], 0, [f"FAIL all: tests did not run: {tail}"])
        results = json.loads(line[len(MARK):])
        if "import_error" in results:
            return finish([], 0, ["FAIL all: package does not import: " + results["import_error"].splitlines()[0][:150]])
        failures = []
        for key, cid in CHECKPOINTS.items():
            mine = {n: r for n, r in results.items() if n.startswith(f"test_{key}_")}
            if not mine:
                failures.append((cid, "no test result"))
                continue
            bad = [r for r in mine.values() if r is not None]
            if bad:
                failures.append((cid, bad[0]))
        return finish(failures, TOTAL - len(failures))
    except Exception as exc:
        print(f"FAIL all: check error: {type(exc).__name__}: {exc}"[:200])
        print(f"SCORE 0/{TOTAL}")
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--inner":
        sys.exit(inner(sys.argv[2], sys.argv[3]))
    if len(sys.argv) < 2:
        print(f"SCORE 0/{TOTAL}")
        sys.exit(1)
    sys.exit(main())
