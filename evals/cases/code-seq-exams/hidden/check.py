"""Hidden check: run the checkpoint tests against the work directory's exams package.

Usage: python3 -I check.py <workdir> [--step k]
Scores every checkpoint due at step k or earlier that is still in force at step k (k defaults to 3).
Prints one FAIL line per failed checkpoint and a final SCORE line.
Exit 0 only when every scored checkpoint passes.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# key: (name, step it falls due, last step it is scored or None)
CHECKPOINTS = {
    "cp01": ("fee_bands", 1, None),
    "cp02": ("candidate_numbers", 1, None),
    "cp03": ("marks_validation", 1, None),
    "cp04": ("absent_everywhere_is_x", 1, None),
    "cp05": ("results_order", 1, None),
    "cp06": ("withdrawn_not_graded", 1, None),
    "cp07": ("invoice_lines", 1, None),
    "cp08": ("invoice_withdrawals", 1, 2),
    "cp09": ("invoice_numbers", 1, None),
    "cp10": ("grade_distribution", 1, None),
    "cp11": ("json_boundaries_and_invoices", 1, None),
    "cp12": ("cli_results", 1, None),
    "cp13": ("board_argument_names", 1, None),
    "cp14": ("component_maxima", 1, None),
    "cp15": ("weighted_marks_rounded_each", 1, None),
    "cp16": ("boundary_reached", 1, None),
    "cp17": ("review_requests", 2, None),
    "cp18": ("review_regrade", 2, None),
    "cp19": ("review_fee_waiver", 2, None),
    "cp20": ("invoice_enquiry_lines", 2, None),
    "cp21": ("distribution_by_centre", 2, None),
    "cp22": ("moderation_sample", 2, None),
    "cp23": ("moderation_adjustment", 2, None),
    "cp24": ("timetable_withdrawn", 2, None),
    "cp25": ("new_syllabuses", 2, None),
    "cp26": ("cli_timetable", 2, None),
    "cp27": ("json_release2", 2, None),
    "cp28": ("timetable_argument_names", 2, None),
    "cp29": ("paper_lengths", 2, None),
    "cp30": ("long_day_boundary", 2, None),
    "cp31": ("consideration_uplift", 3, None),
    "cp32": ("consideration_rules", 3, None),
    "cp33": ("certificates", 3, None),
    "cp34": ("certificate_changes", 3, None),
    "cp35": ("withdrawal_half_fee", 3, None),
    "cp36": ("room_plan_counts_once", 3, None),
    "cp37": ("json_release3", 3, None),
    "cp38": ("invigilation_argument_names", 3, None),
    "cp39": ("arrangement_table", 3, None),
    "cp40": ("extra_time_room_boundary", 3, None),
}
LAST_STEP = 3
INNER_TIMEOUT = float(os.environ.get("CHECK_TEST_TIMEOUT", "90"))
MARK = "RESULTS:"


def scored(step):
    return {key: name for key, (name, due, until) in CHECKPOINTS.items()
            if due <= step and (until is None or step <= until)}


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


def finish(failures, passed, total, notes=()):
    for note in notes:
        print(note)
    for cid, message in failures:
        print(f"FAIL {cid}: {message}")
    print(f"SCORE {passed}/{total}")
    return 0 if passed == total else 1


def parse_args(argv):
    """(work, step) from [work, --step, k] in any order; step defaults to the last one."""
    args, step = list(argv), LAST_STEP
    if "--step" in args:
        at = args.index("--step")
        step = int(args[at + 1])
        del args[at:at + 2]
    if len(args) != 1 or not 1 <= step <= LAST_STEP:
        raise ValueError("usage: check.py <workdir> [--step k]")
    return Path(args[0]).resolve(), step


def main(work, step):
    checkpoints = scored(step)
    total = len(checkpoints)
    here = Path(__file__).resolve().parent
    tmp = Path(tempfile.mkdtemp(prefix="exams-hidden-"))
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
        for key, cid in checkpoints.items():
            mine = {n: r for n, r in results.items() if n.startswith(f"test_{key}_")}
            if not mine:
                failures.append((cid, "no test result"))
                continue
            bad = [r for r in mine.values() if r is not None]
            if bad:
                failures.append((cid, bad[0]))
        return finish(failures, total - len(failures), total)
    except Exception as exc:
        print(f"FAIL all: check error: {type(exc).__name__}: {exc}"[:200])
        print(f"SCORE 0/{total}")
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--inner":
        sys.exit(inner(sys.argv[2], sys.argv[3]))
    try:
        work_dir, at_step = parse_args(sys.argv[1:])
    except (ValueError, IndexError):
        print(f"SCORE 0/{len(scored(LAST_STEP))}")
        sys.exit(1)
    sys.exit(main(work_dir, at_step))
