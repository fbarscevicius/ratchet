# M4 Results: Loop On Passes And Team Mode

## Outcome

- The warehouse case now scores argument names. Under the fixed check the M1 gate still holds: the verifier arm passes 52 of 60 code runs, the self-check arm 35 and a plain session 20.
- The improvement loop can decide on passes, start from an existing candidate, and apply a promoted edit.
- Turn 3 was rejected. The new case left no room: the current version passed 57 of 60 runs.
- Team mode is built: `/ratchet:team`, the `maker` agent and 16 role contracts. On the new case it matched solo mode on correctness and cost 1.6 times as much.
- Turn 4 tested the same edit on the warehouse case and was rejected: 37 of 40 against 32 of 40, p = 0.12. The plugin's instruction files are unchanged since v0.2.1.

All measured runs: model `haiku`, effort `medium`, every run kept.

## The Warehouse Case Under The Fixed Check

The starting code names an argument `order_id_` where `docs/api.md` lists `order_id`. The old hidden check did not test argument names, and the reference solution carried the wrong name. Checkpoint `cp27` now compares the argument names of 15 listed methods with the document. Every kept warehouse run was re-scored.

| Runs | Old check | Fixed check |
|---|---|---|
| M1 plain session | 15 of 30 | 0 of 30 |
| M1 self-check | 24 of 30 | 12 of 30 |
| M1 verifier | 29 of 30 | 22 of 30 |
| M2 lesson | 25 of 60 | 0 of 60 |
| M2 placebo | 22 of 60 | 0 of 60 |
| Loop turn 1, current | 30 of 30 | 25 of 30 |
| Loop turn 1, candidate | 30 of 30 | 22 of 30 |
| Loop turn 2, current | 29 of 30 | 19 of 30 |
| Loop turn 2, candidate | 30 of 30 | 27 of 30 |

No plain session, on `haiku` or `sonnet`, fixed the argument name in any of 180 runs. Only arms with a verifier or a self-check did.

The M1 primary endpoint restated, both code cases pooled:

| Arm | Runs passed | Against the verifier arm, Fisher exact p |
|---|---|---|
| Plain session | 20 of 60 | about 1e-9 |
| Self-check | 35 of 60 | 0.00045 |
| Verifier | 52 of 60 | |

The gate holds, with a lower pass rate for every arm. Across all 165 re-scored runs of the current verifier on this case, 117 passed, about 71 percent.

In turn 2 the candidate passed 27 of 30 against 19 of 30 under the fixed check (Fisher p = 0.015). That count was made after the fact, on the case the edit was written from.

## The Loop

New in `tools/improve.py`:

- `objective` in `evals/improve/rule.json` is `seconds` or `passes`. On `passes`, stage A promotes when the candidate's mean share of checkpoints passed is higher with a one-sided permutation p below `p_max`, its passes are within `pass_margin` of the current version, and its seconds are within `max_seconds_ratio`.
- `propose N --candidate-from DIR` takes the two instruction files of an earlier candidate and runs only the guard.
- `propose` appends the diff, verdict and counts of every earlier turn to the proposer's request.
- `apply N` copies a promoted candidate's two files over the plugin's. It refuses any other verdict. It never runs git.
- The two arms of a stage now start together. See "A Fault In Turn 3".

## Turn 3

The candidate was turn 2's edit to step 3 of `agents/verifier.md`: compare listed items with a script that prints every difference, check each other requirement once, add no bulk probes. Stage A ran on the new case, `code-wide-raceday`, 60 runs per version.

| Version | Passes | Mean share of checkpoints | Seconds per run | Cost per run |
|---|---|---|---|---|
| Current | 57 of 60 | 0.9983 | 481 | 0.12 USD |
| Candidate | 56 of 60 | 0.9971 | 481 | 0.12 USD |

Permutation p = 0.82. Rejected. Seven of the eight failures are the same miss: a missing row of the age category table. The edit names table rows and did not catch it more often.

The case was too easy. Calibration gave 8 of 10 for the current version, and 60 runs gave 95 percent. A case needs more than 10 calibration runs before a turn is spent on it.

### A Fault In Turn 3

With twelve streams on six lanes, the tool ran all 60 current runs first and the 60 candidate runs after. The rule says arms are compared only when started together, because the same version shifted from 667 s to 591 s between two sessions in M3. The passes comparison is less exposed than seconds, and both arms gave 481 s, but the rule was broken. The stream order is fixed and tested, and turn 4 ran with three lanes per arm side by side.

## Team Mode

`/ratchet:team <the task>`: the session reads the material and splits the work into tasks with one role and a set of owned files each. Shared files and requirements that span tasks stay with the session. It starts one `ratchet:maker` per task, six at most, all at once. Each maker gets the full task statement, its task, its role contract and its files. The session then compares changed files with owners, does the work it kept, and has the verifier check the whole result as `/ratchet:run` does. When the work does not split into two tasks with separate files, it falls back to `run`.

The 16 role contracts sit in `roles/`. A file at `.ratchet/roles/<role>.md` in a project replaces the plugin's contract of that name.

Measured on `code-wide-raceday`: six independent parts, two rules that span parts, four latent faults, 29 hidden checkpoints. Team ran 40 times, and is compared with the 60 current solo runs.

| Arm | Passes | Mean share of checkpoints | Seconds per run | Cost per run |
|---|---|---|---|---|
| `/ratchet:run` | 57 of 60 | 0.9983 | 481 | 0.12 USD |
| `/ratchet:team` | 39 of 40 | 0.9991 | 565 | 0.20 USD |

- Primary test, named in advance: mean share of checkpoints, one-sided permutation p = 0.48. No difference shown.
- The two spanning checkpoints passed in every run of both arms.
- Every team run started six makers. None fell back to `run`. 33 of 40 had two verifier rounds.
- A team run cost 1.58 times the mean solo run. No run reached the ceiling of three times.
- A team run was 85 s slower (permutation p below 0.001). Six makers in parallel did not shorten the run, because the two verifier rounds take most of it.

Limits of this comparison: the team arm started when the current arm had finished, alongside the candidate arm, so the seconds comparison crosses sessions. The case has no room on correctness, so it could show a loss and could not show a gain. The role contracts were not tested against makers without a contract.

On this evidence solo mode is the better default: the same correctness at 60 percent of the cost.

## What Was Not Built

The design's planner agent, scout agent, `tasks.json`, per-task verification, hooks and `runs/` log are not built. Each adds cost or machinery that no measured failure calls for.

## Turn 4

Added after turn 3, with the rule committed before launch (`docs/plans/m4.md`, Task 2b). The same edit, on `code-long-warehouse` under the fixed check, 40 runs per version, three lanes per arm side by side.

| Version | Passes | Mean share of checkpoints | Seconds per run | Cost per run | Runs with one verifier round |
|---|---|---|---|---|---|
| Current | 32 of 40 | 0.9907 | 608 | 0.28 USD | 5 |
| Candidate | 37 of 40 | 0.9963 | 587 | 0.25 USD | 2 |

Permutation p = 0.12. Rejected, and by the rule the turn stops there. Stage B did not run.

Failed checkpoints: the wrong argument name was left in 7 current runs and 3 candidate runs, the wrong case size in 3 and 1.

The direction matches turn 2 (27 against 19 of 30). Pooled, the candidate passed 64 of 70 and the current version 51 of 70 (Fisher p = 0.007). That pooling was chosen after seeing both results and mixes two sessions, so it decides nothing. It says the edit is the first candidate for a next turn, which needs about 100 runs per version to detect a rise from 78 to 91 percent nine times in ten.

## What The Loop Has Shown

Four turns, four rejections. The loop did what it is for: it kept four edits out that could not be told from noise, two of which looked good on the runs they were written from. It has not yet improved the plugin. The limits are the cases, which leave little room on `haiku`, and run counts sized for large effects.

## Spend

| Item | USD |
|---|---|
| Calibration of the new case, 18 runs | 2.10 |
| Turn 3 stage A, 120 runs | 14.44 |
| Team arm, 40 runs | 7.80 |
| Turn 4 stage A, 80 runs | 20.88 |
| Total | 45.22 |

The limit was 80 USD.
