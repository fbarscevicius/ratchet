"""Run a sequence case as a tree: each step's variants start from a parent variant's work after the step before."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from runner import (DETAIL_CHARS, FAIL_LINE, ROOT, build_command, check_score, copy_plugin, copy_transcript,
                    load_case, parse_counts, run_check, run_session, subagent_counts, wipe_path)

NAME = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9._-]*")


def validate_tree(tree):
    """Raise ValueError if tree is not a list of steps mapping variant names to plugin, parent and delete."""
    if not isinstance(tree, list) or not tree:
        raise ValueError("the tree must be a non-empty list of steps")
    previous = {None}
    for k, step in enumerate(tree, 1):
        if not isinstance(step, dict) or not step:
            raise ValueError(f"step {k} must map variant names to variants")
        for name, spec in step.items():
            if not NAME.fullmatch(name):
                raise ValueError(f"step {k}: bad variant name {name!r}")
            if not isinstance(spec, dict) or not isinstance(spec.get("plugin"), str):
                raise ValueError(f"step {k} {name}: needs a plugin path")
            if spec.get("parent") not in previous:
                raise ValueError(f"step {k} {name}: parent {spec.get('parent')!r} is not a variant of step {k - 1}")
            for rel in spec.get("delete", []):
                if not isinstance(rel, str) or os.path.isabs(rel) or ".." in Path(rel).parts:
                    raise ValueError(f"step {k} {name}: delete path must stay inside the work directory: {rel}")
        previous = set(step)


def build_plugins(tree, root, tmp):
    """One plugin copy per distinct plugin in tree: root's plugin, with a non-"." plugin's files laid over it."""
    copies = {}
    for step in tree:
        for spec in step.values():
            plugin = spec["plugin"]
            if plugin in copies:
                continue
            source = root / plugin
            if not source.is_dir():
                raise ValueError(f"plugin directory not found: {source}")
            dest = tmp / f"plugin-{len(copies)}"
            copy_plugin(root, dest)
            if plugin != ".":
                copy_plugin(source, dest)
            copies[plugin] = dest
    return copies


def run_variant(case, k, name, spec, start, plugin_copy, dest, model, effort, isolation, wrapper, launch):
    """Run step k of one variant from a copy of start and keep the result in dest; return the row fields it sets."""
    row = {"passed": False, "score": 0.0, "failed": [], "checks_total": None, "checks_passed": None,
           "cost_usd": None, "duration_s": None, "num_turns": None, "subagents": {}, "session_id": None,
           "error": None, "kept": None, "check_output": None}
    try:
        with tempfile.TemporaryDirectory(prefix="ratchet-fork-") as tmp:
            work = Path(tmp) / "work"
            shutil.copytree(start, work, symlinks=True)
            if (case["dir"] / "steps" / str(k)).is_dir():
                shutil.copytree(case["dir"] / "steps" / str(k), work, dirs_exist_ok=True)
            for rel in spec.get("delete", []):
                wipe_path(work, rel)
            cmd = build_command(case, model, effort, plugin_copy, isolation["flags"], wrapper, case["prompts"][k - 1])
            env = {**os.environ, **isolation.get("env", {})}
            session, error, duration = run_session(cmd, work, env, case["timeout_seconds"], launch)
            outcome, stdout, detail = run_check(case["dir"] / "hidden" / "check.py", work, k)
            counts = parse_counts(stdout)
            row.update({
                "passed": outcome == "pass",
                "score": check_score(outcome, stdout),
                "failed": FAIL_LINE.findall(stdout),
                "checks_passed": counts[0] if counts else None,
                "checks_total": counts[1] if counts else None,
                "cost_usd": session.get("total_cost_usd"),
                "duration_s": round(duration, 1),
                "num_turns": session.get("num_turns"),
                "subagents": subagent_counts(session),
                "session_id": session.get("session_id"),
                "error": error,
                "check_output": (detail if outcome != "broken" else "check_timeout" if detail == "timeout"
                                 else f"check_error: {detail}"),
            })
            # The three outputs sit beside work/, so a child copying work/ never sees them.
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(work, dest / "work", symlinks=True)
            if isinstance(session.get("result"), str):
                (dest / "_session_result.txt").write_text(session["result"])
            (dest / "_check_output.txt").write_text(stdout)
            copy_transcript(work, session.get("session_id"), dest / "_transcript")
            row["kept"] = str(dest)
    except Exception as exc:
        note = f"variant_failed: {exc}"[:DETAIL_CHARS]
        row["error"] = f"{row['error']}; {note}" if row["error"] else note
    return row


def run_unit(case, tree, unit, plugins, keep_root, label, model, effort, isolation, wrapper, launch=subprocess.run):
    """Run every step of tree once, variants of a step at the same time; yield one row per variant, step by step."""
    unit_dir = keep_root / f"unit{unit}"
    for k, step in enumerate(tree, 1):
        jobs = {}
        with ThreadPoolExecutor(max_workers=len(step)) as pool:
            for name, spec in step.items():
                parent = spec.get("parent")
                start = case["dir"] / "fixture" if parent is None else unit_dir / f"step{k - 1}-{parent}" / "work"
                jobs[name] = pool.submit(run_variant, case, k, name, spec, start, plugins[spec["plugin"]],
                                         unit_dir / f"step{k}-{name}", model, effort, isolation, wrapper, launch)
        for name, spec in step.items():
            yield {"label": label, "case": case["name"], "unit": unit, "step": k, "variant": name,
                   "parent": spec.get("parent"), "plugin": spec["plugin"], "model": model, "effort": effort,
                   **jobs[name].result()}


def main(argv=None, launch=subprocess.run):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--units", type=int, required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--tree", type=Path, required=True)
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--effort", default="medium")
    parser.add_argument("--first-unit", type=int, default=0)
    args = parser.parse_args(argv)

    tree = json.loads(args.tree.read_text())
    case = load_case(ROOT / "evals" / "cases" / args.case)
    try:
        validate_tree(tree)
        if len(case.get("prompts") or []) != len(tree):
            raise ValueError(f"the tree has {len(tree)} steps; the case has {len(case.get('prompts') or [])} prompts")
    except ValueError as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
    wrapper = (ROOT / "evals" / "arms" / "verify.md").read_text()
    isolation = json.loads((ROOT / "evals" / "isolation.json").read_text())
    out = ROOT / "evals" / "results" / f"{args.label}.jsonl"
    keep_root = ROOT / "evals" / "results" / "kept" / args.label
    out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ratchet-plugin-") as plugin_tmp, out.open("a") as sink:
        plugins = build_plugins(tree, ROOT, Path(plugin_tmp))
        for unit in range(args.first_unit, args.first_unit + args.units):
            for row in run_unit(case, tree, unit, plugins, keep_root, args.label, args.model, args.effort,
                                isolation, wrapper, launch):
                sink.write(json.dumps(row) + "\n")
                sink.flush()
                print(f"unit {unit} step {row['step']} {row['variant']}: {'pass' if row['passed'] else 'fail'} "
                      f"score={row['score']:.2f} cost={row['cost_usd']} error={row['error']}")


if __name__ == "__main__":
    main()
