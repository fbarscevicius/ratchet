"""Hidden check: run the checkpoint tests against the work directory's lending package.

Usage: python3 -I check.py <workdir> [--step k]
Scores every checkpoint due at step k or earlier and not retired by step k
(k defaults to the last step). Prints one FAIL line per failed checkpoint and a
final SCORE line. Exit 0 only when every scored checkpoint passes.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# key: (name, step due, step from which it is no longer scored or None)
CHECKPOINTS = {
    "cp01": ("hold_record", 1, None),
    "cp02": ("hold_refusals", 1, None),
    "cp03": ("hold_limit", 1, None),
    "cp04": ("queue_order", 1, None),
    "cp05": ("ready_on_return", 1, None),
    "cp06": ("hold_expiry", 1, None),
    "cp07": ("cancel_hold", 1, None),
    "cp08": ("renew_with_hold", 1, None),
    "cp09": ("fine_lines", 1, None),
    "cp10": ("payments", 1, None),
    "cp11": ("borrow_block", 1, 3),
    "cp12": ("json_keeps_holds_and_lines", 1, None),
    "cp13": ("dvd_loan_period", 1, None),
    "cp14": ("max_renewals", 1, None),
    "cp15": ("senior_half_before_cap", 1, None),
    "cp16": ("senior_from_65", 1, None),
    "cp17": ("pickup_branch", 2, None),
    "cp18": ("transit_on_return", 2, None),
    "cp19": ("transit_after_expiry_and_cancel", 2, None),
    "cp20": ("in_transit_is_active", 2, None),
    "cp21": ("lost_lines_in_order", 2, None),
    "cp22": ("found_refund_boundary", 2, None),
    "cp23": ("found_item_and_holds", 2, None),
    "cp24": ("lost_charges_block", 2, None),
    "cp25": ("json_keeps_transit_and_lost", 2, None),
    "cp26": ("closure_days", 3, None),
    "cp27": ("due_dates_move", 3, None),
    "cp28": ("pickup_deadline_moves", 3, None),
    "cp29": ("autorenew_window", 3, None),
    "cp30": ("autorenew_reasons", 3, None),
    "cp31": ("autorenew_result", 3, None),
    "cp32": ("block_from_five", 3, None),
    "cp33": ("block_stops_holds", 3, None),
}
LAST_STEP = 3
INNER_TIMEOUT = float(os.environ.get("CHECK_TEST_TIMEOUT", "90"))
MARK = "RESULTS:"


def scored(step):
    """The checkpoint keys scored at this step."""
    return [key for key, (_, due, retired) in CHECKPOINTS.items()
            if due <= step and (retired is None or step < retired)]


def inner(work, tests_dir, keys):
    """Run in a subprocess: execute the tests of the given checkpoints, print a JSON result map."""
    sys.dont_write_bytecode = True
    sys.path.append(work)
    sys.path.append(tests_dir)
    wanted = tuple(f"test_{key}_" for key in keys.split(","))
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
        if not name.startswith(wanted):
            continue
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


def finish(failures, passed, total, notes=()):
    for note in notes:
        print(note)
    for cid, message in failures:
        print(f"FAIL {cid}: {message}")
    print(f"SCORE {passed}/{total}")
    return 0 if passed == total else 1


def main(work, step):
    keys = scored(step)
    total = len(keys)
    here = Path(__file__).resolve().parent
    tmp = Path(tempfile.mkdtemp(prefix="lending-hidden-"))
    try:
        tests = tmp / "tests"
        shutil.copytree(here / "tests", tests, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(here / "check.py", tmp / "inner_check.py")
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(tmp / "inner_check.py"), "--inner", str(work), str(tests),
                 ",".join(keys)],
                cwd=tmp, env=env, capture_output=True, text=True, timeout=INNER_TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            return finish([], 0, total, [f"FAIL all: tests timed out after {INNER_TIMEOUT:g}s"])
        line = next((l for l in reversed(proc.stdout.splitlines()) if l.startswith(MARK)), None)
        if line is None:
            tail = (proc.stderr.strip().splitlines() or ["no output"])[-1][:150]
            return finish([], 0, total, [f"FAIL all: tests did not run: {tail}"])
        results = json.loads(line[len(MARK):])
        if "import_error" in results:
            return finish([], 0, total,
                          ["FAIL all: package does not import: " + results["import_error"].splitlines()[0][:150]])
        failures = []
        for key in keys:
            name = CHECKPOINTS[key][0]
            mine = {n: r for n, r in results.items() if n.startswith(f"test_{key}_")}
            if not mine:
                failures.append((name, "no test result"))
                continue
            bad = [r for r in mine.values() if r is not None]
            if bad:
                failures.append((name, bad[0]))
        return finish(failures, total - len(failures), total)
    except Exception as exc:
        print(f"FAIL all: check error: {type(exc).__name__}: {exc}"[:200])
        print(f"SCORE 0/{total}")
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def parse_args(argv):
    """Return (workdir, step) from argv, or None when the arguments are not usable."""
    args = list(argv)
    step = LAST_STEP
    if "--step" in args:
        at = args.index("--step")
        try:
            step = int(args[at + 1])
        except (IndexError, ValueError):
            return None
        del args[at:at + 2]
    if len(args) != 1 or not 1 <= step <= LAST_STEP:
        return None
    return Path(args[0]).resolve(), step


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--inner":
        sys.exit(inner(sys.argv[2], sys.argv[3], sys.argv[4]))
    parsed = parse_args(sys.argv[1:])
    if parsed is None:
        print(f"SCORE 0/{len(scored(LAST_STEP))}")
        sys.exit(1)
    sys.exit(main(*parsed))
