# Ratchet Improvement Loop Implementation Plan

For agentic workers: use superpowers:subagent-driven-development to implement this plan task by task.

**Goal:** A command that runs one turn of self-improvement on the plugin: show a proposer how the current version actually behaved, let it propose one edit to the `run` skill or the verifier, measure candidate against current side by side, and report a verdict from a rule fixed in advance. Then run it for real.

**Architecture:** `tools/improve.py` has four subcommands that each read and write files under `evals/improve/turn-<n>/`: `packet`, `propose`, `measure`, `decide`. Each can be rerun on its own. The existing runner and summary tool do the measuring. The tool never commits, branches or merges: a turn ends with a diff, a report and a verdict, and the owner decides.

**Tech Stack:** Python 3 standard library, `unittest`, the `claude` command line.

## What The Review Changed

A review of the first draft found that it could not work, and this version differs in substance:

- No degraded setting. Every run is at the shipped setting, `haiku` with `medium` effort.
- The proposer gets no checkpoint names and no check output. It gets what a user would have: the task, the work directory as the session left it, and the transcript of the verifier's reports.
- No word screen. Whether an edit is general is measured on the held-out case.
- No stop for a human inside a turn. The audit is by script, and a person reads the failed runs only when the verdict is promote.

## The Objective

The current version passes 96 of 100 runs on the warehouse case and every recorded run on the other four. There is no room to climb on passes, and manufacturing room with a weaker setting would tune the plugin for a setting nobody uses.

The limit users feel is time: a `run` takes about 620 s on the warehouse case against 214 s for a plain session, and costs twice as much. So the objective of the first turns is seconds per run at equal passes. The risk is plain: the cheapest way to save time is to check less. The rule below is built around that risk, and its power to catch a moderate loss in passes is limited and stated.

When real failures exist as cases with room, the same tool runs with the `passes` objective.

## Cases

| Role | Case | Why |
|---|---|---|
| Train | `code-long-warehouse` | The proposer sees runs of this case. Highest time, and the only case with recorded verifier misses |
| Held out | `code-long-bookings` | Never shown to the proposer. Same shape, different material |
| Harm check | data, document and research cases | Never shown to the proposer |

## Promotion Rule

Stored in `evals/improve/rule.json` before the first turn, applied by code.

Stage A, 30 runs per version on the train case, launched together:

- Candidate passes at least as many runs as current, minus one.
- Candidate mean seconds per run is lower, one-sided permutation test p below 0.05.

A candidate that fails stage A is rejected and the turn ends.

Stage B, only after stage A, candidate version: 30 more runs on the train case, 30 on the held-out case, 10 on each harm-check case. Current version: 30 on the held-out case, launched together.

- Train, candidate over both stages: at least 56 of 60.
- Held out: candidate passes at least as many as current, minus one, and at least 28 of 30.
- Harm check: 30 of 30.
- Mean seconds on the held-out case is not higher than current by more than 5 percent.

Stated power: with standard deviations near 110 s, stage A detects a saving of 15 percent about nine times in ten. A candidate whose true pass rate on the train case fell from 96 to 90 percent still clears "at least 56 of 60" about one time in four. The report of every turn repeats these two figures.

Guards applied to the edit before any run: frontmatter of both files unchanged, and these sentences still present word for word: "Do not change the result or any file in the work directory", "Report only what you observed yourself", "Do not end your turn before the verifier has reported", "Give it nothing else". An edit that removes the verifier, or skips it for some kinds of task, is rejected by the first of the last two.

## Global Constraints

- Work on branch `m3-improve`. Standard library only. No dates and no authorship lines in files. Local commits by the controller are pre-approved; the tool itself never runs git.
- Measured runs use flags from `evals/isolation.json`, a clean plugin copy, `--keep-all`, six streams at most.
- The proposer runs in a temporary directory outside the repository, with the tools Read, Edit, Write, Glob and Grep and no shell. It never receives a hidden check, a reference solution, a checkpoint name or a pass or fail result.
- `tests/test_arms.py` keeps the assertion that `evals/arms/selfcheck.md` holds the procedure text. The assertion on `agents/verifier.md` is removed, and the report states that the M1 comparison describes version 0.1.0.
- Spend within 60 USD. Stage A costs about 18 USD, stage B about 22 USD, the proposer about 2 USD.

---

### Task 1: Runner Records What The Loop Needs

**Files:** `tools/runner.py`, `tests/test_runner.py`. Test first.

1. The row gains `effort` and `session_id` (from the result JSON).
2. Kept runs gain `_transcript/`: the session's transcript files, copied from the session's project directory under `~/.claude/projects/`. Find out by inspection where the verifier subagent's messages are stored (inside the main file or in separate files) and copy what is needed to read the verifier's reports. If no transcript is found, the row's `transcript` is null and the run still counts.

### Task 2: `tools/improve.py`

**Files:** `tools/improve.py`, `tests/test_improve.py`, `evals/improve/rule.json`, `evals/improve/proposer.md`. Test first for the pure parts.

1. `permutation_p(a, b, rounds=10000, seed=0) -> float`: one-sided probability, under no difference, that mean of `b` is at least as far below mean of `a` as observed.
2. `guard(current_dir, candidate_dir, rule) -> list`: problems with an edit, per the guards above. Also rejects an unchanged candidate and any changed file other than the two allowed.
3. `decide_a(rule, cur_rows, cand_rows) -> dict` and `decide_b(rule, rows_by_arm) -> dict`: apply the rule, return `verdict` and every number behind it. A test for each branch.
4. `packet(n, labels)`: from the rows of the given labels, take up to 6 kept runs of the train case, the slowest three and three at random with a fixed seed, plus every run where the transcript shows the verifier reported nothing unmet in every round. For each, write to `turn-<n>/packet/runs/<k>/`: the task prompt, the verifier reports as plain text extracted from the transcript, the session's closing message, and the seconds and verifier rounds. No work directories of failed runs are marked as failed. Write `packet/stats.md`: seconds, cost and rounds per run.
5. `propose(n)`: copy the packet and the current `skills/` and `agents/` to a temporary directory outside the repository and run one headless session there on `opus` with `evals/improve/proposer.md`: read the two instruction files and the runs; find where time goes without anything being caught, or where the checking let something through; make one small edit; do not mention the subject of any task; write `CHANGE.md` with what changed, why, and the mechanism expected, as a statement that the kept runs could confirm or refute. Copy the edited `skills/`, `agents/` and `CHANGE.md` plus an unchanged `.claude-plugin/` to `turn-<n>/candidate/`. Run `guard`; on problems, one retry with the problems appended to the request; then stop.
6. `measure(n, stage)`: write and start `turn-<n>/stage-<a|b>.sh`, which launches the runner streams for that stage in the background (three streams of 10 per version and case) with labels `imp<n>-<stage>-<arm>-<case>-<k>`, and touches a done file. Prints the labels. Does not wait.
7. `decide(n, stage)`: read the rows of the stage's labels, check by script that no check was broken and no run errored, apply `decide_a` or `decide_b`, and write `turn-<n>/report.md`: the diff, `CHANGE.md`, the tables, the verdict, the two power figures, and the kept paths of every failed run.

CLI: `python3 tools/improve.py {packet,propose,measure,decide} N [...]`.

### Task 3: One Real Turn, Then A Second If Budget Allows

Baseline for the packet: 10 fresh runs of the current version on the train case with transcripts kept (about 3 USD), since earlier runs have none. Then packet, propose, stage A, decide. On a stage A pass: stage B, decide, and a blind read of every failed run by an auditor before the verdict is reported. If the first turn is rejected at stage A and at least 22 USD remain, run a second turn with a fresh proposal that is told the first edit and its result.

### Task 4: Report

`docs/m3-results.md`: each turn's edit in full, the mechanism it claimed and whether the kept runs confirm it, counts and seconds per version and case, the verdicts, the spend, and what the loop does not do: it has one train case, it needs the owner to merge, and its guard against a moderate loss in passes is weak. Push branch `m3-improve`. Stop for the owner.
