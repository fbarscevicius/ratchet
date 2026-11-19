"""One turn of self-improvement on the plugin: packet, propose, measure, decide."""
import argparse
import difflib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import summarize

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "evals" / "results"
IMPROVE = ROOT / "evals" / "improve"
PLUGIN_PARTS = (".claude-plugin", "agents", "skills")
ALLOWED = ("skills/run/SKILL.md", "agents/verifier.md")
ROLES = ("held_out", "train", "harm_check")
MAX_STREAMS = 6
PROPOSER_TIMEOUT_SECONDS = 3600
NONE_FOUND = re.compile(r"\b(no|none)\b[^.]*?\b(unmet|fails?|violat\w*|gaps?|discrepanc\w*|defects?)\b", re.I)


def load_rule():
    """Read the promotion rule."""
    return json.loads((IMPROVE / "rule.json").read_text())


def turn_dir(n):
    """Directory of turn n."""
    return IMPROVE / f"turn-{n}"


def permutation_p(a, b, rounds=10000, seed=0):
    """One-sided chance, under no difference, that mean of b is at least as far below mean of a as observed."""
    observed = summarize.mean(a) - summarize.mean(b)
    pooled, rng, hits = list(a) + list(b), random.Random(seed), 0
    for _ in range(rounds):
        rng.shuffle(pooled)
        if summarize.mean(pooled[:len(a)]) - summarize.mean(pooled[len(a):]) >= observed - 1e-9:
            hits += 1
    return (hits + 1) / (rounds + 1)


def plugin_files(root):
    """Contents of every plugin file under root, by relative path."""
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for part in PLUGIN_PARTS for p in sorted((root / part).rglob("*")) if p.is_file()}


def frontmatter(text):
    """The frontmatter block of a markdown file, or an empty string."""
    parts = text.split("---\n", 2)
    return parts[1] if text.startswith("---\n") and len(parts) == 3 else ""


def guard(current_dir, candidate_dir, rule):
    """Problems with the candidate's edit: no change, a change outside the two allowed files, changed frontmatter, a lost invariant."""
    current, candidate = plugin_files(Path(current_dir)), plugin_files(Path(candidate_dir))
    changed = sorted(p for p in set(current) | set(candidate) if current.get(p) != candidate.get(p))
    problems = [] if changed else ["the candidate does not change anything"]
    problems += [f"changed a file other than the two allowed: {p}" for p in changed if p not in ALLOWED]
    for path in ALLOWED:
        if path not in candidate:
            problems.append(f"missing: {path}")
            continue
        text = candidate[path].decode()
        if path in current and frontmatter(text) != frontmatter(current[path].decode()):
            problems.append(f"frontmatter changed: {path}")
        problems += [f'sentence missing from {path}: "{s}"' for s in rule["invariants"].get(path, []) if s not in text]
    return problems


def passes(rows):
    """Passing runs among rows."""
    return sum(r["passed"] for r in rows)


def seconds(rows):
    """Mean seconds per run."""
    return summarize.mean([r["duration_s"] for r in rows])


def decide_a(rule, cur_rows, cand_rows):
    """Stage A: candidate passes within the margin of current and is faster by the permutation test."""
    a = rule["a"]
    cur_s, cand_s = seconds(cur_rows), seconds(cand_rows)
    p = permutation_p([r["duration_s"] for r in cur_rows], [r["duration_s"] for r in cand_rows], a["permutation_rounds"])
    result = {
        "current_runs": len(cur_rows), "current_passes": passes(cur_rows), "current_seconds": cur_s,
        "candidate_runs": len(cand_rows), "candidate_passes": passes(cand_rows), "candidate_seconds": cand_s,
        "p": p,
        "passes_ok": passes(cand_rows) >= passes(cur_rows) - a["pass_margin"],
        "faster": cand_s < cur_s and p < a["p_max"],
    }
    return {"verdict": "pass" if result["passes_ok"] and result["faster"] else "reject", **result}


def decide_b(rule, rows_by_arm):
    """Stage B: train over both stages, held out against current, harm check, held-out seconds."""
    b, cases = rule["b"], rule["cases"]
    cand, cur = rows_by_arm["candidate"], rows_by_arm["current"]
    train = [r for r in cand if r["case"] == cases["train"]]
    held = [r for r in cand if r["case"] == cases["held_out"]]
    held_cur = [r for r in cur if r["case"] == cases["held_out"]]
    harm = [r for r in cand if r["case"] in cases["harm_check"]]
    result = {
        "train_runs": len(train), "train_passes": passes(train),
        "held_out_runs": len(held), "held_out_passes": passes(held), "held_out_seconds": seconds(held),
        "current_held_out_runs": len(held_cur), "current_held_out_passes": passes(held_cur),
        "current_held_out_seconds": seconds(held_cur),
        "harm_check_runs": len(harm), "harm_check_passes": passes(harm),
    }
    result["checks"] = {
        "train": passes(train) >= b["train_min_passes"],
        "held_out": passes(held) >= passes(held_cur) - b["held_out_pass_margin"] and passes(held) >= b["held_out_min_passes"],
        "harm_check": passes(harm) >= b["harm_check_min_passes"],
        "held_out_seconds": seconds(held) <= seconds(held_cur) * b["held_out_max_seconds_ratio"],
    }
    return {"verdict": "promote" if all(result["checks"].values()) else "reject", **result}


def nothing_unmet(report):
    """Whether a verifier report's opening paragraph says it found nothing unmet."""
    opening = report.strip().split("\n\n")[0]
    return bool(NONE_FOUND.search(opening)) and "not met" not in opening.lower()


def verifier_reports(transcript_dir):
    """Final message of each verifier subagent in a kept transcript, in the order they started."""
    found = []
    for meta in Path(transcript_dir).glob("*/subagents/*.meta.json"):
        if json.loads(meta.read_text()).get("agentType") != "ratchet:verifier":
            continue
        lines = [json.loads(line) for line in meta.with_name(meta.name.replace(".meta.json", ".jsonl")).read_text().splitlines() if line.strip()]
        said = [line for line in lines if line.get("type") == "assistant"]
        last = said[-1]["message"]["id"] if said else None
        text = "\n".join(block["text"] for line in said if line["message"]["id"] == last
                         for block in line["message"]["content"] if block.get("type") == "text")
        found.append((lines[0].get("timestamp", "") if lines else "", text))
    return [text for _, text in sorted(found)]


def select_runs(runs, seed=0):
    """The three slowest runs, three more at random, and every run whose verifier reported nothing unmet in every round."""
    order = sorted(range(len(runs)), key=lambda i: -runs[i]["duration_s"])
    slow = order[:3]
    rest = sorted(order[3:])
    chosen = slow + random.Random(seed).sample(rest, min(3, len(rest)))
    chosen += [i for i, r in enumerate(runs)
               if i not in chosen and r["reports"] and all(nothing_unmet(t) for t in r["reports"])]
    return [runs[i] for i in chosen]


def streams(rule, n, stage):
    """Runner streams of a stage as (label, arm, case), held-out streams first."""
    found = []
    for role in ROLES:
        for arm in ("current", "candidate"):
            runs = rule["runs"][stage].get(arm, {}).get(role)
            if not runs:
                continue
            names = rule["cases"][role]
            for case in names if isinstance(names, list) else [names]:
                for k in "abcdefghij"[:runs // rule["stream_runs"]]:
                    found.append((f"imp{n}-{stage}-{arm}-{case}-{k}", arm, case))
    return found


def lanes(found):
    """Split streams into at most MAX_STREAMS lanes that run side by side, each running its streams in turn."""
    count = min(MAX_STREAMS, len(found))
    return [found[i::count] for i in range(count)]


def stage_script(rule, n, stage):
    """Shell script that runs a stage's streams in the background lanes and touches a done file."""
    plugin = {"current": ".", "candidate": f"evals/improve/turn-{n}/candidate"}
    lines = [
        "#!/bin/bash",
        'cd "$(dirname "$0")/../../.."',
        "run() { local label=$1 arm=$2 case=$3 pd=$4",
        f'  python3 tools/runner.py --label "$label" --case "$case" --runs {rule["stream_runs"]} --model {rule["model"]} '
        f'--effort {rule["effort"]} --arm "$arm" --keep-all --max-total-usd 12 --prompt-wrapper-file evals/arms/verify.md '
        '--plugin-dir "$pd" > "evals/results/$label.log" 2>&1',
        '  echo "exit $?" >> "evals/results/$label.log"; }',
    ]
    for lane in lanes(streams(rule, n, stage)):
        lines.append("(" + "; ".join(f"run {label} {arm} {case} {plugin[arm]}" for label, arm, case in lane) + ") &")
    lines.append(f"wait; touch evals/results/imp{n}-{stage}.done")
    return "\n".join(lines) + "\n"


def load_rows(label):
    """Rows of a label, or none when its result file is missing."""
    path = RESULTS / f"{label}.jsonl"
    return summarize.load(path) if path.exists() else []


def packet(n, labels):
    """Write the proposer's packet from kept runs of the train case in the given labels."""
    rule = load_rule()
    case = rule["cases"]["train"]
    rows = [r for label in labels for r in load_rows(label) if r["case"] == case]
    runs = []
    for r in rows:
        r["reports"] = verifier_reports(r["transcript"]) if r.get("transcript") else []
        if r.get("kept"):
            runs.append(r)
    chosen = select_runs(runs)
    out = turn_dir(n) / "packet"
    if out.exists():
        shutil.rmtree(out)
    task = (ROOT / "evals" / "cases" / case / "prompt.md").read_text()
    hidden = shutil.ignore_patterns("_session_result.txt", "_check_output.txt", "_transcript", "__pycache__")
    for k, r in enumerate(chosen, 1):
        dest = out / "runs" / str(k)
        shutil.copytree(r["kept"], dest / "work", symlinks=True, ignore=hidden)
        (dest / "task.md").write_text(task)
        reports = "\n\n".join(f"## Round {i}\n\n{t}" for i, t in enumerate(r["reports"], 1))
        (dest / "verifier.md").write_text(reports or "No verifier report was found in the transcript.\n")
        closing = Path(r["kept"]) / "_session_result.txt"
        (dest / "closing.md").write_text(closing.read_text() if closing.exists() else "")
        (dest / "run.json").write_text(json.dumps({"seconds": r["duration_s"], "verifier_rounds": len(r["reports"])}) + "\n")
    number = {id(r): k for k, r in enumerate(chosen, 1)}
    table = summarize.table(["packet run", "seconds", "cost", "verifier rounds"],
                            [[number.get(id(r), "-"), summarize.fmt(r["duration_s"], 0), summarize.fmt(r["cost_usd"]),
                              len(r["reports"]) if r.get("transcript") else "-"] for r in rows])
    (out / "stats.md").write_text(f"# Runs Of The Current Version\n\n{table}\n")
    print(f"packet: {len(chosen)} runs of {len(rows)} in {out}")


def propose_once(request, work_from, dest):
    """Run the proposer once in a temporary directory and copy its edit to dest; return the session result."""
    with tempfile.TemporaryDirectory(prefix="ratchet-propose-") as tmp:
        tmp = Path(tmp)
        shutil.copytree(work_from / "packet", tmp / "packet")
        for part in ("skills", "agents"):
            shutil.copytree(ROOT / part, tmp / part)
        cmd = ["claude", "-p", request, "--output-format", "json", "--model", "opus",
               "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "acceptEdits",
               "--allowedTools", "Read", "Edit", "Write", "Glob", "Grep",
               "--disallowedTools", "Bash", "WebSearch", "WebFetch", "Agent", "--max-budget-usd", "3"]
        proc = subprocess.run(cmd, cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=PROPOSER_TIMEOUT_SECONDS)
        try:
            session = json.loads(proc.stdout)
        except json.JSONDecodeError:
            session = {"result": proc.stdout[-2000:], "stderr": proc.stderr[-2000:]}
        if dest.exists():
            shutil.rmtree(dest)
        for part in ("skills", "agents"):
            shutil.copytree(tmp / part, dest / part)
        shutil.copytree(ROOT / ".claude-plugin", dest / ".claude-plugin")
        if (tmp / "CHANGE.md").is_file():
            shutil.copy2(tmp / "CHANGE.md", dest / "CHANGE.md")
    return session


def propose(n):
    """Ask the proposer for one edit, guard it, and retry once with the problems appended."""
    rule, turn = load_rule(), turn_dir(n)
    request = (IMPROVE / "proposer.md").read_text()
    history = turn / "history.md"
    if history.is_file():
        request += "\n" + history.read_text()
    dest, attempts = turn / "candidate", []
    for attempt in (1, 2):
        session = propose_once(request, turn, dest)
        problems = guard(ROOT, dest, rule)
        if not (dest / "CHANGE.md").is_file():
            problems.append("CHANGE.md was not written")
        attempts.append({"attempt": attempt, "cost_usd": session.get("total_cost_usd"),
                         "result": session.get("result"), "problems": problems})
        (turn / "propose.json").write_text(json.dumps(attempts, indent=2) + "\n")
        if not problems:
            print(f"candidate ready: {dest}")
            return
        request += "\n\nA previous attempt was rejected for these reasons:\n" + "\n".join(f"- {p}" for p in problems) + "\n"
    print("candidate rejected:\n" + "\n".join(f"- {p}" for p in problems))
    sys.exit(1)


def stage_rows(rule, n, stage):
    """Rows of a stage, and of stage A too for stage B, with problems that make the stage unreadable."""
    rows, problems = [], []
    for s in ("a",) if stage == "a" else ("a", "b"):
        for label, _, _ in streams(rule, n, s):
            got = load_rows(label)
            if len(got) != rule["stream_runs"]:
                problems.append(f"{label}: {len(got)} of {rule['stream_runs']} runs")
            problems += [f"{label} run {r['run']}: broken check" for r in got if summarize.is_broken(r)]
            problems += [f"{label} run {r['run']}: error {r['error']}" for r in got if r.get("error")]
            rows += got
    return rows, problems


def stage_decision(rule, n, stage):
    """Verdict and numbers of a stage, or verdict invalid with the problems."""
    rows, problems = stage_rows(rule, n, stage)
    if problems:
        return {"verdict": "invalid", "problems": problems}, rows
    by_arm = {arm: [r for r in rows if r["arm"] == arm] for arm in ("current", "candidate")}
    if stage == "a":
        return decide_a(rule, by_arm["current"], by_arm["candidate"]), rows
    return decide_b(rule, by_arm), rows


def measure(n, stage):
    """Write and start the stage script in the background; print its labels."""
    rule, turn = load_rule(), turn_dir(n)
    problems = guard(ROOT, turn / "candidate", rule)
    if stage == "b" and stage_decision(rule, n, "a")[0]["verdict"] != "pass":
        problems.append("stage A has not passed")
    labels = [label for label, _, _ in streams(rule, n, stage)]
    problems += [f"results already exist: {label}" for label in labels if (RESULTS / f"{label}.jsonl").exists()]
    if problems:
        print("not started:\n" + "\n".join(f"- {p}" for p in problems), file=sys.stderr)
        sys.exit(1)
    script = turn / f"stage-{stage}.sh"
    script.write_text(stage_script(rule, n, stage))
    RESULTS.mkdir(parents=True, exist_ok=True)
    subprocess.Popen(["bash", str(script)], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)
    print("\n".join(labels))


def diff(candidate):
    """Unified diff of the two allowed files from the current version to the candidate."""
    out = []
    for path in ALLOWED:
        old, new = (ROOT / path).read_text(), (candidate / path).read_text()
        out += difflib.unified_diff(old.splitlines(keepends=True), new.splitlines(keepends=True), f"current/{path}", f"candidate/{path}")
    return "".join(out)


def decide(n, stage):
    """Apply the rule to the stage's rows and write the turn's report."""
    rule, turn = load_rule(), turn_dir(n)
    stages = ("a",) if stage == "a" else ("a", "b")
    decisions = {s: stage_decision(rule, n, s) for s in stages}
    rows = decisions[stages[-1]][1]
    change = turn / "candidate" / "CHANGE.md"
    table = []
    for arm, case in sorted({(r["arm"], r["case"]) for r in rows}):
        st = summarize.stats([r for r in rows if (r["arm"], r["case"]) == (arm, case)])
        table.append([arm, case, st["runs"], st["passes"], summarize.fmt(st["duration_s"], 0), summarize.fmt(st["cost_usd"])])
    failed = [f"- {os.path.relpath(r['kept'], ROOT)}" if r.get("kept") else f"- {r['arm']} {r['case']} run {r['run']}, not kept"
              for r in rows if not r["passed"]]
    lines = [f"# Turn {n}", "",
             " ".join(f"Stage {s.upper()}: {d['verdict']}." for s, (d, _) in decisions.items()), "",
             "## Change", "", change.read_text().strip() if change.exists() else "No CHANGE.md.", "",
             "## Diff", "", "```diff", diff(turn / "candidate").rstrip(), "```", "",
             "## Runs", "", summarize.table(["arm", "case", "runs", "passes", "seconds per run", "cost per run"], table), ""]
    for s, (d, _) in decisions.items():
        lines += [f"## Stage {s.upper()} Decision", "", "```json", json.dumps(d, indent=2), "```", ""]
    lines += ["## Power", "", *[f"- {p}" for p in rule["power"]], "",
              "## Failed Runs", "", *(failed or ["None."]), ""]
    (turn / "report.md").write_text("\n".join(lines))
    print(f"stage {stage}: {decisions[stage][0]['verdict']}; report in {turn / 'report.md'}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("packet", "propose", "measure", "decide"))
    parser.add_argument("n", type=int)
    parser.add_argument("rest", nargs="*")
    args = parser.parse_args(argv)
    if args.command == "packet":
        if not args.rest:
            parser.error("packet needs at least one label")
        packet(args.n, args.rest)
    elif args.command == "propose":
        propose(args.n)
    else:
        if args.rest not in (["a"], ["b"]):
            parser.error(f"{args.command} needs a stage: a or b")
        (measure if args.command == "measure" else decide)(args.n, args.rest[0])


if __name__ == "__main__":
    main()
