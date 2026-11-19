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
PROJECTS = Path.home() / ".claude" / "projects"
CHECK_TIMEOUT_SECONDS = 120
DETAIL_CHARS = 500
# Runs check.py as __main__ with argv [check.py, work]; an uncaught exception exits 3, SystemExit keeps its code.
CHECK_WRAPPER = """import runpy, sys, traceback
sys.argv = sys.argv[1:]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit:
    raise
except BaseException:
    traceback.print_exc()
    sys.exit(3)
"""


def load_case(case_dir):
    """Read a case directory into a dict."""
    meta = json.loads((case_dir / "case.json").read_text())
    return {"name": case_dir.name, "dir": case_dir, **meta}


def build_command(case, model, effort, plugin_dir, flags, wrapper=None):
    """Build the headless command for one run, placing the case prompt in wrapper's {task} if given."""
    task = (case["dir"] / "prompt.md").read_text()
    cmd = [
        "claude", "-p", wrapper.replace("{task}", task) if wrapper else task,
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


def parse_score(stdout):
    """Fraction k/n when the final non-blank line is a valid `SCORE k/n`, else None."""
    lines = [line for line in stdout.splitlines() if line.strip()]
    match = SCORE_LINE.fullmatch(lines[-1]) if lines else None
    if match:
        got, total = int(match[1]), int(match[2])
        if 0 < total and got <= total:
            return got / total
    return None


def run_check(check, work):
    """Run a hidden check on work; return (outcome, stdout, detail), outcome being pass, fail or broken."""
    try:
        proc = subprocess.run([sys.executable, "-I", "-c", CHECK_WRAPPER, str(check), str(work)],
                              capture_output=True, text=True, timeout=CHECK_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        return "broken", "", "timeout"
    if proc.returncode in (0, 1):
        return ("pass" if proc.returncode == 0 else "fail"), proc.stdout, proc.stdout.strip()[:DETAIL_CHARS]
    stderr = proc.stderr.strip()[-DETAIL_CHARS:]
    return "broken", proc.stdout, f"rc={proc.returncode}: {stderr}" if stderr else f"rc={proc.returncode}"


def copy_transcript(work, session_id, dest):
    """Copy the session's transcript and its subagent files from the project directory to dest; return dest, or None if absent."""
    project = PROJECTS / re.sub(r"[^A-Za-z0-9]", "-", str(Path(work).resolve()))
    main = project / f"{session_id}.jsonl"
    if not session_id or not main.is_file():
        return None
    if dest.is_symlink() or dest.is_file():
        dest.unlink()
    elif dest.exists():
        shutil.rmtree(dest)
    dest.mkdir()
    shutil.copy2(main, dest)
    if (project / session_id).is_dir():
        shutil.copytree(project / session_id, dest / session_id)
    return str(dest)


def run_once(case, run_index, arm, model, effort, plugin_dir, isolation, launch=subprocess.run,
             keep_dir=None, keep_all=False, wrapper=None):
    """Run one session on a fresh fixture copy, then the hidden check; keep the work dir in keep_dir on failure, or always with keep_all."""
    with tempfile.TemporaryDirectory(prefix="ratchet-") as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(case["dir"] / "fixture", work)
        cmd = build_command(case, model, effort, plugin_dir, isolation["flags"], wrapper)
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
        # The check runs even after an error: partial work can still pass.
        outcome, check_stdout, detail = run_check(case["dir"] / "hidden" / "check.py", work)
        passed = outcome == "pass"
        partial = parse_score(check_stdout) if outcome == "fail" else None
        # A failing exit never earns a full score; a broken check or timeout earns nothing.
        score = 1.0 if passed else partial if partial is not None and partial < 1.0 else 0.0
        if outcome != "broken":
            check_output = detail
        else:
            check_output = "check_timeout" if detail == "timeout" else f"check_error: {detail}"
        kept = transcript = None
        if keep_dir is not None and (keep_all or not passed):
            dest = Path(keep_dir) / f"{case['name']}-run{run_index}"
            try:
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(work, dest, symlinks=True)
                # Links copied from the session must not redirect these writes outside dest.
                for name in ("_session_result.txt", "_check_output.txt"):
                    (dest / name).unlink(missing_ok=True)
                if isinstance(session.get("result"), str):
                    (dest / "_session_result.txt").write_text(session["result"])
                (dest / "_check_output.txt").write_text(check_stdout)
                kept = str(dest)
                transcript = copy_transcript(work, session.get("session_id"), dest / "_transcript")
            except Exception as exc:
                note = f"keep_failed: {exc}"[:DETAIL_CHARS]
                error = f"{error}; {note}" if error else note
    stats = session.get("subagent_stats")
    by_type = stats.get("by_type") if isinstance(stats, dict) else None
    return {
        "case": case["name"],
        "shape": case["shape"],
        "arm": arm,
        "model": model,
        "effort": effort,
        "run": run_index,
        "passed": passed,
        "score": score,
        "cost_usd": session.get("total_cost_usd"),
        "duration_s": round(duration, 1),
        "num_turns": session.get("num_turns"),
        "error": error,
        "check_output": check_output,
        "kept": kept,
        "session_id": session.get("session_id"),
        "transcript": transcript,
        "subagents": dict(by_type) if isinstance(by_type, dict) else {},
    }


def load_cases(cases_dir, pattern):
    """Load every matching case directory that has a case.json."""
    return [load_case(d) for d in sorted(cases_dir.iterdir())
            if d.is_dir() and (d / "case.json").exists() and fnmatch(d.name, pattern)]


def charge(row, case):
    """Cost to count against the total cap; unknown cost counts as the case cap."""
    return row["cost_usd"] if row["cost_usd"] is not None else case["max_budget_usd"]


def main(argv=None, launch=subprocess.run):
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
    parser.add_argument("--keep-all", action="store_true")
    parser.add_argument("--arm")
    parser.add_argument("--prompt-wrapper-file", type=Path)
    args = parser.parse_args(argv)

    wrapper = None
    if args.prompt_wrapper_file:
        wrapper = args.prompt_wrapper_file.read_text()
        if "{task}" not in wrapper:
            print(f"prompt wrapper has no {{task}} token: {args.prompt_wrapper_file}", file=sys.stderr)
            sys.exit(1)
    isolation = json.loads((ROOT / "evals" / "isolation.json").read_text())
    cases = load_cases(args.cases_dir, args.case)
    arm = args.arm or ("plugin" if args.plugin_dir else "plain")
    out = ROOT / "evals" / "results" / f"{args.label}.jsonl"
    keep_dir = (ROOT / "evals" / "results" / "artifacts" / args.label
                if args.keep_failed or args.keep_all else None)

    # The session gets a copy of the plugin parts only: the repository also holds hidden checks and solutions.
    with tempfile.TemporaryDirectory(prefix="ratchet-plugin-") as plugin_tmp:
        plugin_copy = None
        if args.plugin_dir:
            plugin_copy = Path(plugin_tmp) / "plugin"
            for name in (".claude-plugin", "agents", "skills", "roles"):
                if (args.plugin_dir / name).is_dir():
                    shutil.copytree(args.plugin_dir / name, plugin_copy / name)
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            sink = out.open("x")
        except FileExistsError:
            print(f"results file already exists: {out} (use a new --label)", file=sys.stderr)
            sys.exit(1)
        spent = 0.0
        with sink:
            for case in cases:
                for run_index in range(args.runs):
                    if spent + case["max_budget_usd"] > args.max_total_usd:
                        print(f"stopped: total cap {args.max_total_usd} reached at {spent:.2f}")
                        sys.exit(2)
                    row = run_once(case, run_index, arm, args.model, args.effort, plugin_copy, isolation,
                                   launch=launch, keep_dir=keep_dir, keep_all=args.keep_all, wrapper=wrapper)
                    spent += charge(row, case)
                    sink.write(json.dumps(row) + "\n")
                    sink.flush()
                    print(f"{row['case']} run {run_index}: "
                          f"{'pass' if row['passed'] else 'fail'} "
                          f"cost={row['cost_usd']} error={row['error']} total={spent:.2f}")


if __name__ == "__main__":
    main()
