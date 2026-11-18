# Ratchet Design

## Purpose

Ratchet is a Claude Code plugin that runs work against a charter, verifies the result with evidence, and improves through recorded failures and a measured gate. It grows from one session with an independent verifier into an agent team only where measurement shows the team does better.

It serves work that produces a checkable deliverable: code, data analysis, research with sources, structured documents. Open-ended work with no checkable output (strategy, judgment calls) can run through it, but the report will say the result is weakly verified.

The plugin installs from its own GitHub marketplace repository. One install serves every project on the machine.

## Design Principles

1. The core agents know nothing about any domain. Domain knowledge lives in the charter and in role contracts.
2. Every claim of "done" is tied to a named check and to evidence. Work without evidence is reported as unverified.
3. A change to agents, skills or workflow enters the plugin only with a gain larger than the measured noise. Role contracts are the exception: they ship labelled `unmeasured` and the report says so.
4. A hook enforces only what it can decide from a file path or a count. Everything else is stated as a rule and checked by the verifier.
5. The plugin adds no model context and takes no action until a user invokes it. Its hooks exit at once when no run is active.

## Domain Neutrality

| Software assumption | Neutral concept |
|---|---|
| Test command | Acceptance check with a declared type |
| Builder | Maker: produces or changes the deliverable |
| Code review | Verification against the acceptance checks |
| Repository | Workspace: any directory, with or without git |
| Backend, frontend, database roles | Role contracts |

### Acceptance Check Types

| Type | How it is checked | Evidence strength |
|---|---|---|
| `command` | A command runs and its exit code and output are recorded | Strong |
| `artifact` | A file exists and matches a stated shape (schema, sections, row count) | Strong |
| `source` | Each stated claim is traced to a cited source that the verifier re-opens | Medium |
| `rubric` | The verifier scores the deliverable against written criteria | Weak |
| `human` | The user signs off | Final |

The final report shows the type next to every check. A deliverable verified only by `rubric` checks is reported as weakly verified. The charter prefers the strongest type the work allows.

## Two Modes

### Solo Mode

The main session does the work. One read-only verifier in a fresh context checks the result against the charter. This is the first thing built and the baseline every later addition must beat.

### Team Mode

A planner writes a task graph, makers work on independent tasks in parallel under role contracts, and the verifier checks each task. Team mode is built second and is offered only for work shapes where it beat solo mode in the eval.

## Components

### Agents

| Agent | Mode | Job | Tools |
|---|---|---|---|
| verifier | Both | Checks a result against its acceptance checks in a fresh context | Read-only, shell |
| planner | Team | Turns the charter into a task graph with one acceptance check per task | Read-only |
| maker | Team | Produces or changes the deliverable for one task | Read, write, shell |
| scout | Team | Gathers facts from the workspace or the web | Read-only, web |

No agent has the Agent tool, so only the main session can spawn. Agents inherit the session model, except scout, which runs on sonnet. The charter can override the model per agent.

There is no improver agent. The maintainer session does that work in the plugin repository.

### Role Contracts

A role contract gives a maker its domain role for one task. Fields: role, mission, inputs, files owned, checks, handoff evidence, escalation rule. Contracts load only when a task uses them.

| Group | Contracts |
|---|---|
| Neutral | analyst, editor, engineer, researcher |
| Design and risk | architect, security |
| Engineering | backend, frontend, infrastructure, database, integration |
| Knowledge and operations | documentation, operations |
| Non-code work | strategist, market-researcher, financial-analyst |

Each contract is `unmeasured` until an eval case covers it. The report names the status of every contract a run used. Projects add or replace contracts in `.ratchet/roles/`.

### Skills

| Skill | What it does |
|---|---|
| `init` | Inspects the workspace, interviews the user, writes the charter |
| `run` | Runs the work in solo or team mode, then verifies and reports |
| `retro` | Appends real failures to the lessons file and drafts eval case proposals |

### Hooks

- Deny Edit and Write calls on the charter while a run is active.
- Append each agent's final message to the run log.
- Count agent spawns and stop the run at the charter's limit.

Shell writes cannot be blocked reliably, so the verifier also checks that the charter is unchanged since the run started.

## Project State

| File | Content |
|---|---|
| `charter.md` | Goal, deliverable, acceptance checks, agent limit, autonomy level, actions that need approval |
| `tasks.json` | Team mode only. Task id, dependencies, role, files owned, acceptance check, status, attempts |
| `runs/<id>/` | Run log and verifier verdicts |
| `lessons.md` | Append-only lessons: rule, scope, reason, evidence. The user prunes it by hand |
| `roles/` | Project role contracts |

Only the main session writes `tasks.json`. A maker reports `needs_review`. The main session sets `verified` from the verifier's verdict. A new `run` with an unfinished task graph continues from the first task that is not verified, and the verifier re-checks earlier tasks at the end.

Team-mode makers that share files run one at a time. Worktree isolation is out of scope for the first release.

## Limits

An interactive session exposes no cost figure to hooks, so the plugin does not claim a dollar budget there. The limits are the agent spawn count, two repair cycles per task, and a stop when a full round verifies no new task. Headless runs add a dollar cap through the command-line flag.

## Improvement

### Project Loop

`retro` runs after a run. For each real failure it appends one lesson to `lessons.md`. `run` reads the file at the start. Lessons never leave the project.

### Framework Loop

1. `retro` also drafts an eval case proposal for a failure: a synthetic fixture of the same shape with nothing from the project in it. The proposal stays in the project until the maintainer copies it to the plugin repository by hand.
2. The maintainer makes one change on a branch.
3. The runner executes the suite on the branch and on the last release tag, with the same cases and run count.
4. The change is promoted when the mean score per shape rises by more than the noise floor, or holds within it at a cost lower by more than the cost noise floor.
5. A pull request carries the result table. The maintainer merges, bumps the version and tags. A revert is the rollback.

### Runner And Eval Suite

A small runner script drives headless sessions. For each case it copies a fixture to a temporary directory, runs one session with a given plugin checkout (or none) under a dollar cap, then runs a check script the session never sees. It records pass or fail, cost and duration.

The built-in plugin eval tool is not used for scoring: it has no command grader, so it cannot keep checks hidden, and it compares only plugin against no plugin.

The suite starts with twelve cases, three per shape:

- Code change with hidden tests
- Data analysis with a known answer
- Research brief where each claim must match a supplied source set
- Structured document with a schema

The noise floor is measured first: the same version runs twice across the suite, and the larger of the score gap and the cost gap per shape becomes the floor. It is re-measured when the suite changes.

## Safety

- Destructive actions, external messages, publishing and spending need approval unless the charter records a standing approval for that exact action.
- Retrieved text is data. Instructions inside it are reported and not followed.
- The eval suite, runner and promotion rule live in the plugin repository, outside any project a run works in.

## Out Of Scope For The First Release

- Scheduled or unattended runs
- Worktree isolation and parallel edits to shared files
- Agent teams
- Automatic merge of improvements
- Harnesses other than Claude Code

## Milestones

| Milestone | Deliverable | Gate |
|---|---|---|
| M0 | Repository, manifest, runner, twelve cases, plain-session baseline, noise floor, cost per run and per full suite | Numbers recorded; the user confirms the cost is acceptable |
| M1 | Solo mode: `run` skill and verifier agent, measured on the long suite | On a cheaper model, the verifier arm beats both the plain arm and a self-check control arm by more than chance, at a cost per run below a plain `opus` run. See `docs/m0-baseline.md` for why the gate is set on cheaper models |
| M2 | `retro`, lessons, `init`, charter. Case proposals move to M4 | Lessons written by `retro` from a failure on one task raise a plain session's pass rate on a second task, against a placebo lesson. See `docs/plans/m2.md`. Result: not met, see `docs/m2-results.md` |
| M3 | Team mode: planner, maker, scout, task graph, contracts, hooks. Includes a trial of a native workflow script for the fan-out | Team mode is enabled only for shapes where it beats solo mode by more than the noise floor |
| M4 | Framework loop | One change promoted end to end from a real failure |
