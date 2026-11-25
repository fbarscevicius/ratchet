# Ratchet

Ratchet is a Claude Code plugin. It does a task, then has an independent verifier in a fresh context check the result against the task statement and its source material, and fixes what the verifier finds.

## Install

```
/plugin marketplace add fbarscevicius/ratchet
/plugin install ratchet@ratchet
```

The repository is private, so the GitHub account in use needs access to it.

## Use

```
/ratchet:run <the task>
```

The session does the task, starts the verifier, fixes each confirmed finding, verifies once more if anything changed, and ends with what was checked, what was fixed and what remains unverified. The verifier never edits the work.

The plugin adds nothing to a session until `/ratchet:run` is invoked.

Two more skills are included. Neither is shown to improve results; see `docs/m2-results.md`.

- `/ratchet:init` writes `.ratchet/charter.md`: the goal, the deliverable, and acceptance checks with a type each. When a charter exists, `/ratchet:run` reads it, gives it to the verifier, and reports on each check.
- `/ratchet:retro` appends a lesson to `.ratchet/lessons.md` for each real failure of the work just done. The file is a record for you. `run` does not read it, because lessons from one task did not help on another in the measurement.

## Team Mode

```
/ratchet:team <the task>
```

The session reads the material and splits the work into tasks, each with one role and its own files. It starts one maker agent per task, six at most, all at once, and keeps shared files and requirements that span tasks for itself. The verifier then checks the whole result as in `/ratchet:run`. When the work does not split into two tasks with separate files, the session follows `run` instead.

Each maker works under a role contract from `roles/`: analyst, editor, engineer, researcher, architect, security, backend, frontend, infrastructure, database, integration, documentation, operations, strategist, market-researcher, financial-analyst. A file at `.ratchet/roles/<role>.md` in your project replaces the plugin's contract of that name, and a new file there adds a role.

Use `/ratchet:run` by default. On the one task measured, team mode matched it on correctness, cost 1.6 times as much and took 85 s longer. Team mode is for work too wide for one session to hold, and that case is unmeasured.

## What Was Measured

All runs on `haiku`. Full results are in `docs/m1-results.md` and `docs/m4-results.md`.

Two long code tasks with hidden checks, 30 runs each per arm:

| Arm | Runs passed | Cost per run | Time per run |
|---|---|---|---|
| Plain session | 20 of 60 | 0.14 USD | about 220 s |
| Same checking procedure, run by the session on its own work | 35 of 60 | 0.22 USD | about 290 s |
| `/ratchet:run` | 52 of 60 | 0.24 USD | about 590 s |

On data, document and research tasks the plugin lost no passes: 45 of 45, against 44 of 45 for a plain session.

One code task with six independent parts:

| Arm | Runs passed | Cost per run | Time per run |
|---|---|---|---|
| `/ratchet:run` | 57 of 60 | 0.12 USD | 481 s |
| `/ratchet:team` | 39 of 40 | 0.20 USD | 565 s |

## Limits

- The results cover three code tasks on one model. On `opus` and `fable` a plain session already passed every run of the first tasks, so the plugin is unlikely to add much there.
- A run takes two to three times as long as a plain session.
- The verifier checks the result against the material it is given. It cannot check a requirement that is written nowhere.
- The role contracts are untested against makers that have no contract.
- Keeping verifier findings as saved checks between tasks is untested. All three cases written for that test were too easy to show a difference (`docs/m5-results.md`).
- Keeping a fault that a person reports, as a script or as a sentence, and applying it to later tasks did not raise results in a 40-unit test. The sessions kept and used the corrections, and the code written for the fix already carried them (`docs/m6-results.md`).
- The design's planner and scout agents, task file, per-task verification, hooks and run log are not built. No measured failure calls for them.

## Improving The Plugin

`tools/improve.py` tests one edit to `skills/run/SKILL.md` or `agents/verifier.md` against the current version, under a rule fixed in advance in `evals/improve/rule.json`.

```
python3 tools/improve.py packet N <labels>   # kept runs of the current version for the proposer
python3 tools/improve.py propose N           # one session proposes one edit and its mechanism
python3 tools/improve.py measure N a         # current and candidate, started together
python3 tools/improve.py decide N a          # apply the rule, write evals/improve/turn-N/report.md
python3 tools/improve.py measure N b         # held-out and harm-check cases, after stage A passes
python3 tools/improve.py decide N b
python3 tools/improve.py apply N             # copy a promoted edit into the plugin; never runs git
```

The measured runs need the `claude` command line and spend on your account. Reports of each turn are in `evals/improve/`. Four turns have run and all four edits were rejected, so the instruction files are as released in v0.2.1.

## Repository

- `skills/`, `agents/`, `roles/`: the plugin.
- `evals/`, `tools/`: the eval cases, the runner, the summary tools and the improvement loop.
- `docs/`: design, plans and results.
