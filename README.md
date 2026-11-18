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

- `/ratchet:init` writes `.ratchet/charter.md`: the goal, the deliverable, and acceptance checks with a type each. To work against it, name it in the task: `/ratchet:run do the work described in .ratchet/charter.md`.
- `/ratchet:retro` appends a lesson to `.ratchet/lessons.md` for each real failure of the work just done. The file is a record for you. `run` does not read it, because lessons from one task did not help on another in the measurement.

## What Was Measured

Two long code tasks with hidden checks, 30 runs each per arm, on `haiku`. Full results are in `docs/m1-results.md`.

| Arm | Runs passed | Cost per run | Time per run |
|---|---|---|---|
| Plain session | 35 of 60 | 0.14 USD | about 220 s |
| Same checking procedure, run by the session on its own work | 47 of 60 | 0.22 USD | about 290 s |
| `/ratchet:run` | 59 of 60 | 0.24 USD | about 590 s |

On data, document and research tasks the plugin lost no passes: 45 of 45, against 44 of 45 for a plain session.

## Limits

- The result covers two tasks of one kind on one model. On `opus` and `fable` a plain session already passed every run of these tasks, so the plugin is unlikely to add much there.
- A run takes two to three times as long as a plain session.
- The verifier checks the result against the material it is given. It cannot check a requirement that is written nowhere.

## Repository

- `skills/`, `agents/`: the plugin.
- `evals/`, `tools/`: the eval cases, the runner and the summary tools.
- `docs/`: design, plans and results.
