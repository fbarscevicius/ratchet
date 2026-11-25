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
PLUGIN_PARTS = (".claude-plugin", "agents", "skills", "roles")
# Runs check.py as __main__ with argv [check.py, work, ...]; an uncaught exception exits 3, SystemExit keeps its code.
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


def build_command(case, model, effort, plugin_dir, flags, wrapper=None, prompt="prompt.md"):
    """Build the headless command for one session, placing the prompt file in wrapper's {task} if given."""
    task = (case["dir"] / prompt).read_text()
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
FAIL_LINE = re.compile(r"^FAIL ([^\s:]+):", re.M)


def parse_counts(stdout):
    """(k, n) when the final non-blank line is a valid `SCORE k/n`, else None."""
    lines = [line for line in stdout.splitlines() if line.strip()]
    match = SCORE_LINE.fullmatch(lines[-1]) if lines else None
    if match:
        got, total = int(match[1]), int(match[2])
        if 0 < total and got <= total:
            return got, total
    return None


def parse_score(stdout):
    """Fraction k/n when the final non-blank line is a valid `SCORE k/n`, else None."""
    counts = parse_counts(stdout)
    return counts[0] / counts[1] if counts else None


def check_score(outcome, stdout):
    """Share of checkpoints of one check: 1.0 on a pass, the SCORE fraction below 1 on a fail, else 0."""
    if outcome == "pass":
        return 1.0
    partial = parse_score(stdout) if outcome == "fail" else None
    # A failing exit never earns a full score; a broken check or timeout earns nothing.
    return partial if partial is not None and partial < 1.0 else 0.0


def copy_plugin(source, dest):
    """Copy the plugin parts under source into dest, over what dest already holds."""
    for name in PLUGIN_PARTS:
        if (source / name).is_dir():
            shutil.copytree(source / name, dest / name, dirs_exist_ok=True)


def run_check(check, work, step=None):
    """Run a hidden check on work, with `--step step` if given; return (outcome, stdout, detail), outcome being pass, fail or broken."""
    extra = ["--step", str(step)] if step is not None else []
    try:
        proc = subprocess.run([sys.executable, "-I", "-c", CHECK_WRAPPER, str(check), str(work), *extra],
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


def run_session(cmd, work, env, timeout, launch):
    """Launch one headless session in work; return (session, error, seconds)."""
    session, error = {}, None
    started = time.monotonic()
    try:
        proc = launch(cmd, cwd=work, env=env, capture_output=True, text=True,
                      stdin=subprocess.DEVNULL, timeout=timeout)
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
    return session, error, time.monotonic() - started


def subagent_counts(session):
    """Subagent launches by type from a session result."""
    stats = session.get("subagent_stats")
    by_type = stats.get("by_type") if isinstance(stats, dict) else None
    return dict(by_type) if isinstance(by_type, dict) else {}


def wipe_path(work, rel):
    """Delete work/rel without following a link out of work."""
    target = work / rel
    if not target.parent.resolve().is_relative_to(work.resolve()):
        return
    if target.is_symlink() or target.is_file():
        target.unlink()
    elif target.is_dir():
        shutil.rmtree(target)


def sequence_score(first, last):
    """1 minus the checkpoints failing after the last step but not after the first, over those scored at the last."""
    if last["outcome"] == "pass":
        return 1.0
    counts = parse_counts(last["stdout"]) if last["outcome"] == "fail" else None
    if counts is None:
        return 0.0
    got, total = counts
    failed = set(last["failed"])
    # An output that does not name each failing checkpoint (e.g. `FAIL all`) counts every failure as new.
    new = len(failed - set(first["failed"])) if len(failed) == total - got else total - got
    return 1 - new / total


def run_once(case, run_index, arm, model, effort, plugin_dir, isolation, launch=subprocess.run,
             keep_dir=None, keep_all=False, wrapper=None, wipe=None):
    """Run each prompt of a case in one fresh fixture copy, each followed by the hidden check.

    A case with a `prompts` list is a sequence: before step k, `steps/<k>/` is copied in and, after
    the first step, wipe (relative to the work dir) is deleted. The work dir is kept in keep_dir on
    failure, or always with keep_all.
    """
    prompts = case.get("prompts")
    sequence = prompts is not None
    env = {**os.environ, **isolation.get("env", {})}
    check = case["dir"] / "hidden" / "check.py"
    steps = []
    with tempfile.TemporaryDirectory(prefix="ratchet-") as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(case["dir"] / "fixture", work)
        for k, prompt in enumerate(prompts or ["prompt.md"], 1):
            if sequence:
                if k > 1 and wipe:
                    wipe_path(work, wipe)
                if (case["dir"] / "steps" / str(k)).is_dir():
                    shutil.copytree(case["dir"] / "steps" / str(k), work, dirs_exist_ok=True)
            cmd = build_command(case, model, effort, plugin_dir, isolation["flags"], wrapper, prompt)
            session, error, duration = run_session(cmd, work, env, case["timeout_seconds"], launch)
            # The check runs even after an error: partial work can still pass.
            outcome, stdout, detail = run_check(check, work, k if sequence else None)
            passed = outcome == "pass"
            score = check_score(outcome, stdout)
            if outcome != "broken":
                check_output = detail
            else:
                check_output = "check_timeout" if detail == "timeout" else f"check_error: {detail}"
            steps.append({"session": session, "error": error, "duration": duration, "outcome": outcome,
                          "stdout": stdout, "passed": passed, "score": score, "check_output": check_output,
                          "failed": FAIL_LINE.findall(stdout)})
        last = steps[-1]
        if sequence:
            errors = [f"step {k}: {s['error']}" for k, s in enumerate(steps, 1) if s["error"]]
            error = "; ".join(errors) or None
        else:
            error = last["error"]
        kept = transcript = None
        if keep_dir is not None and (keep_all or not last["passed"]):
            dest = Path(keep_dir) / f"{case['name']}-run{run_index}"
            suffixes = [f"-{k}" for k in range(1, len(steps) + 1)] if sequence else [""]
            try:
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(work, dest, symlinks=True)
                for suffix, step in zip(suffixes, steps):
                    # Links copied from the session must not redirect these writes outside dest.
                    for name in (f"_session_result{suffix}.txt", f"_check_output{suffix}.txt"):
                        (dest / name).unlink(missing_ok=True)
                    if isinstance(step["session"].get("result"), str):
                        (dest / f"_session_result{suffix}.txt").write_text(step["session"]["result"])
                    (dest / f"_check_output{suffix}.txt").write_text(step["stdout"])
                kept = str(dest)
                for suffix, step in zip(suffixes, steps):
                    transcript = copy_transcript(work, step["session"].get("session_id"), dest / f"_transcript{suffix}")
            except Exception as exc:
                note = f"keep_failed: {exc}"[:DETAIL_CHARS]
                error = f"{error}; {note}" if error else note
    costs = [s["session"].get("total_cost_usd") for s in steps]
    known = [c for c in costs if c is not None]
    subagents = {}
    for s in steps:
        for kind, count in subagent_counts(s["session"]).items():
            subagents[kind] = subagents.get(kind, 0) + count
    turns = [s["session"].get("num_turns") for s in steps if s["session"].get("num_turns") is not None]
    row = {
        "case": case["name"],
        "shape": case["shape"],
        "arm": arm,
        "model": model,
        "effort": effort,
        "run": run_index,
        "passed": last["passed"],
        "score": sequence_score(steps[0], last) if sequence else last["score"],
        "cost_usd": sum(known) if known else None,
        "duration_s": round(sum(s["duration"] for s in steps), 1),
        "num_turns": sum(turns) if turns else None,
        "error": error,
        "check_output": last["check_output"],
        "kept": kept,
        "session_id": last["session"].get("session_id"),
        "transcript": transcript,
        "subagents": subagents,
    }
    if sequence:
        row["final_score"] = last["score"]
        row["steps"] = [{"passed": s["passed"], "score": s["score"], "failed": s["failed"],
                         "cost_usd": s["session"].get("total_cost_usd"), "duration_s": round(s["duration"], 1),
                         "subagents": subagent_counts(s["session"]), "session_id": s["session"].get("session_id"),
                         "error": s["error"]} for s in steps]
    return row


def load_cases(cases_dir, pattern):
    """Load every matching case directory that has a case.json."""
    return [load_case(d) for d in sorted(cases_dir.iterdir())
            if d.is_dir() and (d / "case.json").exists() and fnmatch(d.name, pattern)]


def charge(row, case):
    """Cost to count against the total cap; an unknown cost counts as the case cap, per step in a sequence."""
    costs = [s["cost_usd"] for s in row["steps"]] if "steps" in row else [row["cost_usd"]]
    return sum(c if c is not None else case["max_budget_usd"] for c in costs)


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
    parser.add_argument("--wipe-between-steps", metavar="PATH",
                        help="path, relative to the work directory, deleted before each step after the first")
    args = parser.parse_args(argv)

    wipe = args.wipe_between_steps
    if wipe is not None and (os.path.isabs(wipe) or ".." in Path(wipe).parts):
        print(f"--wipe-between-steps must stay inside the work directory: {wipe}", file=sys.stderr)
        sys.exit(1)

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
            copy_plugin(args.plugin_dir, plugin_copy)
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
                    if spent + case["max_budget_usd"] * len(case.get("prompts") or [1]) > args.max_total_usd:
                        print(f"stopped: total cap {args.max_total_usd} reached at {spent:.2f}")
                        sys.exit(2)
                    row = run_once(case, run_index, arm, args.model, args.effort, plugin_copy, isolation,
                                   launch=launch, keep_dir=keep_dir, keep_all=args.keep_all, wrapper=wrapper,
                                   wipe=wipe)
                    spent += charge(row, case)
                    sink.write(json.dumps(row) + "\n")
                    sink.flush()
                    print(f"{row['case']} run {run_index}: "
                          f"{'pass' if row['passed'] else 'fail'} "
                          f"cost={row['cost_usd']} error={row['error']} total={spent:.2f}")


if __name__ == "__main__":
    main()
