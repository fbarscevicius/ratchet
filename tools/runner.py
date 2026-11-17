"""Run eval cases in headless sessions and score them with hidden checks."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK_TIMEOUT_SECONDS = 120


def load_case(case_dir):
    """Read a case directory into a dict."""
    meta = json.loads((case_dir / "case.json").read_text())
    return {"name": case_dir.name, "dir": case_dir, **meta}


def build_command(case, model, effort, plugin_dir, flags):
    """Build the headless command for one run."""
    cmd = [
        "claude", "-p", (case["dir"] / "prompt.md").read_text(),
        "--output-format", "json",
        "--model", model,
        "--effort", effort,
        "--max-budget-usd", str(case["max_budget_usd"]),
        "--max-turns", str(case["max_turns"]),
        *flags,
    ]
    if plugin_dir:
        cmd += ["--plugin-dir", str(plugin_dir)]
    return cmd


SCORE_LINE = re.compile(r"\s*SCORE (\d+)/(\d+)\s*")


def parse_score(stdout, passed):
    """Fraction from the last valid SCORE line, else 1.0 if passed and 0.0 if not."""
    for line in reversed(stdout.splitlines()):
        match = SCORE_LINE.fullmatch(line)
        if match:
            got, total = int(match[1]), int(match[2])
            if total > 0 and got <= total:
                return got / total
    return 1.0 if passed else 0.0


def run_once(case, run_index, arm, model, effort, plugin_dir, isolation, launch=subprocess.run,
             keep_dir=None):
    """Run one session on a fresh fixture copy, then run the hidden check; keep the work dir on failure if keep_dir is set."""
    with tempfile.TemporaryDirectory(prefix="ratchet-") as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(case["dir"] / "fixture", work)
        cmd = build_command(case, model, effort, plugin_dir, isolation["flags"])
        env = {**os.environ, **isolation.get("env", {})}
        session, error = {}, None
        started = time.monotonic()
        try:
            proc = launch(cmd, cwd=work, env=env, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=case["timeout_seconds"])
            try:
                session = json.loads(proc.stdout)
            except json.JSONDecodeError:
                error = "unparseable_output"
            if not isinstance(session, dict):
                session, error = {}, "unparseable_output"
            if session.get("is_error"):
                error = session.get("subtype") or "session_error"
        except subprocess.TimeoutExpired:
            error = "timeout"
        duration = time.monotonic() - started
        check_stdout = ""
        # The check runs even after an error: partial work can still pass.
        try:
            check = subprocess.run(
                [sys.executable, "-I", str(case["dir"] / "hidden" / "check.py"), str(work)],
                capture_output=True, text=True, timeout=CHECK_TIMEOUT_SECONDS,
            )
            # Exit 0 passes, 1 fails; anything else, or an uncaught exception (also exit 1), is broken.
            broken = check.returncode not in (0, 1) or (
                check.returncode == 1 and "Traceback" in check.stderr)
            passed = check.returncode == 0
            check_stdout = check.stdout
            # A failing exit never earns a full score; a passing exit always does.
            score = 0.0 if broken else 1.0 if passed else parse_score(check.stdout, False)
            if not passed and score == 1.0:
                score = 0.0
            check_output = (f"check_error: {check.stderr[-300:]}" if broken
                            else check.stdout.strip()[:500])
        except subprocess.TimeoutExpired:
            passed, score, check_output = False, 0.0, "check_timeout"
        kept = None
        if keep_dir is not None and not passed:
            dest = Path(keep_dir) / f"{case['name']}-run{run_index}"
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(work, dest)
            if isinstance(session.get("result"), str):
                (dest / "_session_result.txt").write_text(session["result"])
            (dest / "_check_output.txt").write_text(check_stdout)
            kept = str(dest)
    return {
        "case": case["name"],
        "shape": case["shape"],
        "arm": arm,
        "run": run_index,
        "passed": passed,
        "score": score,
        "cost_usd": session.get("total_cost_usd"),
        "duration_s": round(duration, 1),
        "num_turns": session.get("num_turns"),
        "error": error,
        "check_output": check_output,
        "kept": kept,
    }


def load_cases(cases_dir, pattern):
    """Load every matching case directory that has a case.json."""
    return [load_case(d) for d in sorted(cases_dir.iterdir())
            if d.is_dir() and (d / "case.json").exists() and fnmatch(d.name, pattern)]


def prepare_output(out):
    """Exit with code 1 if the results file exists; otherwise create its directory."""
    if out.exists():
        print(f"results file already exists: {out} (use a new --label)", file=sys.stderr)
        sys.exit(1)
    out.parent.mkdir(parents=True, exist_ok=True)


def charge(row, case):
    """Cost to count against the total cap; unknown cost counts as the case cap."""
    return row["cost_usd"] if row["cost_usd"] is not None else case["max_budget_usd"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    parser.add_argument("--cases-dir", type=Path, default=ROOT / "evals" / "cases")
    parser.add_argument("--case", default="*")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--model", default="fable")
    parser.add_argument("--effort", default="medium")
    parser.add_argument("--plugin-dir", type=Path)
    parser.add_argument("--max-total-usd", type=float, default=25.0)
    parser.add_argument("--keep-failed", action="store_true")
    args = parser.parse_args()

    isolation = json.loads((ROOT / "evals" / "isolation.json").read_text())
    cases = load_cases(args.cases_dir, args.case)
    arm = "plugin" if args.plugin_dir else "plain"
    out = ROOT / "evals" / "results" / f"{args.label}.jsonl"
    prepare_output(out)
    keep_dir = ROOT / "evals" / "results" / "artifacts" / args.label if args.keep_failed else None

    spent = 0.0
    with out.open("a") as sink:
        for case in cases:
            for run_index in range(args.runs):
                if spent + case["max_budget_usd"] > args.max_total_usd:
                    print(f"stopped: total cap {args.max_total_usd} reached at {spent:.2f}")
                    sys.exit(2)
                row = run_once(case, run_index, arm, args.model, args.effort,
                               args.plugin_dir, isolation, keep_dir=keep_dir)
                spent += charge(row, case)
                sink.write(json.dumps(row) + "\n")
                sink.flush()
                print(f"{row['case']} run {run_index}: "
                      f"{'pass' if row['passed'] else 'fail'} "
                      f"cost={row['cost_usd']} error={row['error']} total={spent:.2f}")


if __name__ == "__main__":
    main()
