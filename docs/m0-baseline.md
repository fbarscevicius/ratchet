# M0 Baseline

Note: the warehouse case was later found to score no argument names, and its reference solution carried a wrong name. Counts for that case in this report are under the old check. The re-score under the fixed check is in `docs/m4-results.md`.

## Setup

- Sessions run headless through `tools/runner.py`, one fresh copy of the case fixture per run, scored by a hidden check.
- Isolation flags are in `evals/isolation.json`. A positive control confirmed that user-level instructions do not reach the sessions.
- Effort is `medium` for every run. No plugin is loaded: these are plain sessions.
- A run passes only when every checkpoint passes. The partial score is the share of checkpoints passed.

## Quick Suite

Twelve short cases in `evals/quick/`, three per work shape, three runs each on `fable`.

| Shape | Runs | Passes | Cost per run | Seconds per run |
|---|---|---|---|---|
| code | 9 | 9 | 0.29 | 31 |
| data | 9 | 9 | 0.19 | 15 |
| document | 9 | 9 | 0.28 | 20 |
| research | 9 | 9 | 0.25 | 19 |

Every case passed every run in 3 to 5 turns. The quick suite cannot show a gain. It is kept as a cheap check that nothing is broken, at about 9 USD per batch.

## Long Suite

Four cases in `evals/cases/`, one per work shape, each with 24 to 28 checkpoints.

| Case | Material | Checkpoints |
|---|---|---|
| `code-long-bookings` | 20 Python files, 13 docs, 12 issues | 28 |
| `data-long-subscriptions` | 10 tables, 22,142 rows, 3 docs | 25 |
| `document-long-office-move` | 12 files, 10,550 words, 2 CSV files | 28 |
| `research-long-fleet-telematics` | 32 source documents, 10,721 words | 24 |

### Three Runs Per Case

| Model | Passes | Cost for one run of all four cases |
|---|---|---|
| fable | 12 of 12 | 4.28 |
| opus | 12 of 12 | 2.30 |
| sonnet | 12 of 12 | 0.88 |
| haiku | 11 of 12 | 0.25 |

The `fable` row counts runs that could be scored against the corrected research check. Two early research runs were not kept and are left out.

### Thirty Runs Per Case

Counts are after audit. Every failed run was kept and read against the prompt and fixture. Research failures that came from evidence rules that were too narrow are counted as passes: the rules were corrected and the kept runs re-scored. The last such rule was found during the M1 audit.

| Case | sonnet passes | sonnet cost per run | haiku passes | haiku cost per run |
|---|---|---|---|---|
| code | 27 of 30 | 0.21 | 16 of 30 | 0.12 |
| data | 30 of 30 | 0.13 | 29 of 30 | 0.02 |
| document | 27 of 30 | 0.21 | 29 of 30 | 0.03 |
| research | 30 of 30 | 0.18 | 29 of 30 | 0.02 |
| All | 114 of 120 (95%) | 0.72 for all four | 103 of 120 (86%) | 0.19 for all four |

`fable` and `opus` were not run thirty times. Their failure rate on these cases is unknown beyond zero failures in twelve runs.

## What The Failures Look Like

All 23 remaining failures are fair: the material states the requirement and the session missed it.

- A failed run almost always misses one checkpoint. Mean partial scores are 0.98 or higher for every model and case.
- 14 of the 17 code failures are one requirement: a time parser that contradicts the docs, which no issue file lists.
- In at least five failed runs the session's closing message claims work that its output does not contain (a buffer left at 30 minutes and reported as 20, a refund window cited and not changed, 37 seats allocated and 40 reported).
- One data failure is a single unit error that makes seven metrics wrong by a factor of 100.

## What This Means For The Next Milestone

1. On these cases a plain `fable` or `opus` session leaves no measured room for improvement. A team or a verifier cannot be shown to help there.
2. `sonnet` matches `fable` on 95 percent of runs at about one sixth of the cost. `haiku` does so on 86 percent at about one twentieth.
3. The measurable target is the gap in point 2: a cheaper model plus an independent verifier that reaches the reliability of the expensive models, at a total cost below theirs.
4. The failures are the kind a verifier can catch: one missed requirement, often contradicted by the session's own summary.

## Limits Of These Numbers

- One case per shape. A result on a shape is a result on one task.
- Thirty runs give a wide interval. 27 of 30 is consistent with a true pass rate from about 74 to 97 percent.
- The noise floor between two batches of the same version was not measured, because the first candidate for comparison does not exist yet. It must be measured on the model and cases used for the first comparison.
- Four evidence rules in the research case were found too narrow and corrected. More may remain. Failed runs must be kept and audited in every comparison.

## Cost Of A Comparison

One arm of 30 runs on all four long cases costs about 22 USD on `sonnet` and about 6 USD on `haiku`, before the cost of any verifier.
