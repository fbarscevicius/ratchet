"""One turn of self-improvement on the plugin: packet, propose, measure, decide."""
import argparse
import difflib
import json
import os
import random
import re
import shutil
import string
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
GOALS = {
    "seconds": "The goal is fewer seconds per run with no loss in what the checking catches.",
    "passes": "The goal is more checkpoints passed per run, with seconds per run about the same or fewer.",
}
NONE_FOUND = re.compile(r"\b(no|none)\b[^.]*?\b(unmet|fails?|violat\w*|gaps?|discrepanc\w*|defects?)\b", re.I)


def resolve(rule):
    """The rule with the settings of its objective in force; the top level holds those of seconds."""
    if rule["objective"] not in GOALS:
        raise ValueError(f"unknown objective: {rule['objective']}")
    return {**rule, **rule.get(rule["objective"], {})}


def load_rule():
    """Read the promotion rule."""
    return resolve(json.loads((IMPROVE / "rule.json").read_text()))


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


def scores(rows):
    """Fraction of checkpoints passed in each row."""
    return [summarize.row_score(r) for r in rows]


def decide_a_passes(rule, cur_rows, cand_rows):
    """Stage A on passes: higher mean score by the permutation test, passes within the margin, seconds within the ratio."""
    a = rule["a"]
    cur_score, cand_score = summarize.mean(scores(cur_rows)), summarize.mean(scores(cand_rows))
    p = permutation_p(scores(cand_rows), scores(cur_rows), a["permutation_rounds"])
    result = {
        "current_runs": len(cur_rows), "current_passes": passes(cur_rows), "current_score": cur_score,
        "current_seconds": seconds(cur_rows),
        "candidate_runs": len(cand_rows), "candidate_passes": passes(cand_rows), "candidate_score": cand_score,
        "candidate_seconds": seconds(cand_rows),
        "p": p,
        "higher": cand_score > cur_score and p < a["p_max"],
        "passes_ok": passes(cand_rows) >= passes(cur_rows) - a["pass_margin"],
        "seconds_ok": seconds(cand_rows) <= seconds(cur_rows) * a["max_seconds_ratio"],
    }
    ok = result["higher"] and result["passes_ok"] and result["seconds_ok"]
    return {"verdict": "pass" if ok else "reject", **result}


def decide_b_passes(rule, rows_by_arm):
    """Stage B on passes: each held-out case within the margin of current, every harm-check run passes."""
    cases = rule["cases"]
    cand, cur = rows_by_arm["candidate"], rows_by_arm["current"]
    harm = [r for r in cand if r["case"] in cases["harm_check"]]
    result = {"held_out": {}, "harm_check_runs": len(harm), "harm_check_passes": passes(harm), "checks": {}}
    for case in cases["held_out"]:
        held = [r for r in cand if r["case"] == case]
        held_cur = [r for r in cur if r["case"] == case]
        result["held_out"][case] = {"runs": len(held), "passes": passes(held),
                                    "current_runs": len(held_cur), "current_passes": passes(held_cur)}
        result["checks"][f"held_out {case}"] = passes(held) >= passes(held_cur) - rule["b"]["held_out_pass_margin"]
    result["checks"]["harm_check"] = passes(harm) == len(harm)
    return {"verdict": "promote" if all(result["checks"].values()) else "reject", **result}


def decide_a(rule, cur_rows, cand_rows):
    """Stage A: candidate passes within the margin of current and is faster by the permutation test."""
    if rule["objective"] == "passes":
        return decide_a_passes(rule, cur_rows, cand_rows)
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
    if rule["objective"] == "passes":
        return decide_b_passes(rule, rows_by_arm)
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
    """Runner streams of a stage as (label, arm, case, runs), held-out streams first; the last stream of a case takes the remainder.

    The two arms alternate, so the lanes start both at the same time.
    """
    found, size = [], rule["stream_runs"]
    for role in ROLES:
        counts = {}
        for arm in ("current", "candidate"):
            runs = rule["runs"][stage].get(arm, {}).get(role, 0)
            counts[arm] = [size] * (runs // size) + ([runs % size] if runs % size else [])
        names = rule["cases"][role]
        for case in names if isinstance(names, list) else [names]:
            for i, k in enumerate(string.ascii_lowercase[:max(map(len, counts.values()))]):
                found += [(f"imp{n}-{stage}-{arm}-{case}-{k}", arm, case, c[i]) for arm, c in counts.items() if i < len(c)]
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
        "run() { local label=$1 arm=$2 case=$3 runs=$4 pd=$5",
        f'  python3 tools/runner.py --label "$label" --case "$case" --runs "$runs" --model {rule["model"]} '
        f'--effort {rule["effort"]} --arm "$arm" --keep-all --max-total-usd {rule.get("stream_max_usd", 12)} --prompt-wrapper-file evals/arms/verify.md '
        '--plugin-dir "$pd" > "evals/results/$label.log" 2>&1',
        '  echo "exit $?" >> "evals/results/$label.log"; }',
    ]
    for lane in lanes(streams(rule, n, stage)):
        lines.append("(" + "; ".join(f"run {label} {arm} {case} {runs} {plugin[arm]}" for label, arm, case, runs in lane) + ") &")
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


def verdicts(report):
    """(stage, verdict) pairs from the verdict line at the top of a turn report."""
    return re.findall(r"Stage ([AB]): (\w+)\.", report.split("\n## ")[0])


def report_section(report, heading):
    """Body of a report's own section; the last match skips headings copied in from CHANGE.md."""
    start = report.rfind(f"\n## {heading}\n")
    if start < 0:
        return ""
    body = report[start + len(heading) + 5:]
    end = body.find("\n## ")
    return (body if end < 0 else body[:end]).strip()


def history(n, base=None):
    """Diff, verdict and run counts of every turn before n that has a report."""
    base, parts = base or IMPROVE, []
    turns = [(int(m.group(1)), p) for p in base.glob("turn-*") if (m := re.fullmatch(r"turn-(\d+)", p.name))]
    for k, turn in sorted(turns):
        report = turn / "report.md"
        if k >= n or not report.is_file():
            continue
        text = report.read_text()
        verdict = " ".join(f"Stage {s}: {v}." for s, v in verdicts(text))
        parts.append(f"## Turn {k}\n\n{verdict}\n\n{report_section(text, 'Diff')}\n\n{report_section(text, 'Runs')}")
    if not parts:
        return ""
    return "# Earlier Turns\n\nThe edit measured in each earlier turn, its verdict and its runs.\n\n" + "\n\n".join(parts) + "\n"


def place(source, dest):
    """Make dest a candidate from the skills, agents and CHANGE.md under source, with the repository's .claude-plugin."""
    if dest.exists():
        shutil.rmtree(dest)
    for part in ("skills", "agents"):
        shutil.copytree(source / part, dest / part)
    shutil.copytree(ROOT / ".claude-plugin", dest / ".claude-plugin")
    if (source / "CHANGE.md").is_file():
        shutil.copy2(source / "CHANGE.md", dest / "CHANGE.md")


def candidate_problems(rule, dest):
    """Guard problems of a candidate, and a missing CHANGE.md."""
    problems = guard(ROOT, dest, rule)
    if not (dest / "CHANGE.md").is_file():
        problems.append("CHANGE.md was not written")
    return problems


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
        place(tmp, dest)
    return session


def propose(n, candidate_from=None):
    """Ask the proposer for one edit, guard it, and retry once with the problems appended; or seed the edit from an existing candidate."""
    rule, turn = load_rule(), turn_dir(n)
    dest, attempts = turn / "candidate", []
    if candidate_from:
        # The seed may predate files added since, so only its two instruction files are taken.
        place(ROOT, dest)
        for path in ALLOWED + ("CHANGE.md",):
            shutil.copy2(Path(candidate_from) / path, dest / path)
        problems = candidate_problems(rule, dest)
        if problems:
            print("candidate rejected:\n" + "\n".join(f"- {p}" for p in problems))
            sys.exit(1)
        print(f"candidate ready: {dest}")
        return
    request = (IMPROVE / "proposer.md").read_text().replace("{goal}", GOALS[rule["objective"]])
    earlier = history(n)
    if earlier:
        request += "\n" + earlier
    written = turn / "history.md"
    if written.is_file():
        request += "\n" + written.read_text()
    for attempt in (1, 2):
        session = propose_once(request, turn, dest)
        problems = candidate_problems(rule, dest)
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
        for label, _, _, runs in streams(rule, n, s):
            got = load_rows(label)
            if len(got) != runs:
                problems.append(f"{label}: {len(got)} of {runs} runs")
            problems += [f"{label} run {r['run']}: broken check" for r in got if summarize.is_broken(r)]
            problems += [f"{label} run {r['run']}: error {r['error']}" for r in got if r.get("error")]
            rows += [{**r, "stage": s} for r in got]
    return rows, problems


def stage_decision(rule, n, stage):
    """Verdict and numbers of a stage, or verdict invalid with the problems."""
    rows, problems = stage_rows(rule, n, stage)
    if problems:
        return {"verdict": "invalid", "problems": problems}, rows
    # On passes, stage B judges only its own runs; stage A rows stay in for the report.
    used = [r for r in rows if r["stage"] == stage] if rule["objective"] == "passes" else rows
    by_arm = {arm: [r for r in used if r["arm"] == arm] for arm in ("current", "candidate")}
    if stage == "a":
        return decide_a(rule, by_arm["current"], by_arm["candidate"]), rows
    return decide_b(rule, by_arm), rows


def measure(n, stage):
    """Write and start the stage script in the background; print its labels."""
    rule, turn = load_rule(), turn_dir(n)
    problems = guard(ROOT, turn / "candidate", rule)
    if stage == "b" and stage_decision(rule, n, "a")[0]["verdict"] != "pass":
        problems.append("stage A has not passed")
    labels = [s[0] for s in streams(rule, n, stage)]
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
    lines += ["## Power", "", *([f"- {p}" for p in rule["power"]] or ["None stated."]), "",
              "## Failed Runs", "", *(failed or ["None."]), ""]
    (turn / "report.md").write_text("\n".join(lines))
    print(f"stage {stage}: {decisions[stage][0]['verdict']}; report in {turn / 'report.md'}")


def apply(n):
    """Copy a promoted candidate's two instruction files over the repository's and print those that changed."""
    turn = turn_dir(n)
    report = turn / "report.md"
    found = verdicts(report.read_text()) if report.is_file() else []
    verdict = found[-1][1] if found else "missing"
    if verdict != "promote":
        print(f"not applied: the last verdict of turn {n} is {verdict}, not promote", file=sys.stderr)
        sys.exit(1)
    for path in ALLOWED:
        source, target = turn / "candidate" / path, ROOT / path
        if source.read_bytes() != target.read_bytes():
            shutil.copy2(source, target)
            print(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("packet", "propose", "measure", "decide", "apply"))
    parser.add_argument("n", type=int)
    parser.add_argument("rest", nargs="*")
    parser.add_argument("--candidate-from", help="propose: seed the candidate from this candidate directory")
    args = parser.parse_args(argv)
    if args.candidate_from and args.command != "propose":
        parser.error("--candidate-from goes with propose")
    if args.candidate_from and Path(args.candidate_from).resolve() == (turn_dir(args.n) / "candidate").resolve():
        parser.error("--candidate-from is this turn's own candidate")
    if args.command == "packet":
        if not args.rest:
            parser.error("packet needs at least one label")
        packet(args.n, args.rest)
    elif args.command == "propose":
        propose(args.n, args.candidate_from)
    elif args.command == "apply":
        apply(args.n)
    else:
        if args.rest not in (["a"], ["b"]):
            parser.error(f"{args.command} needs a stage: a or b")
        (measure if args.command == "measure" else decide)(args.n, args.rest[0])


if __name__ == "__main__":
    main()
