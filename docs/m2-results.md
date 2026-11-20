# M2 Results

Note: the warehouse case was later found to score no argument names, and its reference solution carried a wrong name. Counts for that case in this report are under the old check. The re-score under the fixed check is in `docs/m4-results.md`.

## Outcome

The lesson gate in `docs/plans/m2.md` is not met. Lessons that `retro` wrote from a failure on one code task did not raise a plain session's pass rate on a second code task: 25 of 60 against 22 of 60 for a placebo lesson, one-sided Fisher exact p = 0.35. `run` therefore does not read the lessons file.

The change that makes `run` read a charter missed its first regression bar, was reverted, and was restored after a larger check with a concurrent control. The verifier is the version measured in M1.

`retro` and `init` ship as skills the user invokes. Neither is shown to improve results.

## Lesson Generation

Source: the first failed plain run of `code-long-bookings` kept from M1, with this report: "A reviewer found that the command line reads a time with no zone as UTC. The documentation says it is venue local time." Each draw is one headless `retro` session on `haiku`, followed by a second session with the same report to confirm that nothing is added on a repeat. All eight draws wrote exactly one entry with the four fields, and none changed the file on the repeat.

Screen, fixed before generation: the rule has at most 60 words and none of ten words tied to the source task.

- First version of `retro`: 0 of 5 draws passed. Every rule was about time zones. The draws are in `evals/m2/v1/`.
- The rule guidance was revised once, to ask for the check that would have caught the failure in work on a different subject. The revision was made after seeing the five draws and before any measured run.
- Second version: 3 of 3 draws passed. All three state one habit: run a case that omits each input the documents give a default for, and compare with the stated default. The texts are `evals/m2/lesson-1.md` to `lesson-3.md`, used as produced.

## Counts

Target `code-long-warehouse`, model `haiku`, no plugin loaded, 120 runs, no errors, no broken checks.

| Arm | Passes | Partial score | Cost per run | Seconds per run |
|---|---|---|---|---|
| lesson 1 | 6 of 20 | | 0.13 | 231 |
| lesson 2 | 11 of 20 | | 0.14 | 239 |
| lesson 3 | 8 of 20 | | 0.15 | 221 |
| lesson, pooled | 25 of 60 | 0.97 | 0.14 | 230 |
| placebo | 22 of 60 | 0.97 | 0.13 | 215 |
| plain, M1 reference | 15 of 30 | 0.98 | 0.13 | 214 |

Failed checkpoints: `case_eaches` 31 in the lesson arm and 34 in the placebo arm, `allocation_tiebreak` 7 and 7, `reorder_at_point` 3 and 2.

The placebo arm did no better than the M1 plain reference, so a preamble alone does not help.

## Audit

The 73 failed runs were checked by script, not read blind. For each failed checkpoint the run still holds the faulty line of the starting code: 65 of 65 for the case size, 14 of 14 for the ordering key, 5 of 5 for the reorder comparison. The first two checkpoints were judged fair in the M1 audit. For the third, `docs/stock.md` in the fixture states "at or below".

## Why The Lessons Did Not Carry

The lessons name one habit, about omitted inputs and defaults. The failures on the second task are a wrong pack size, a missing ordering step and an off-by-one. None is reached by that habit. A lesson drawn from one failure describes that failure's cause. It carried no further here, even between two tasks built with the same class of fault.

This does not test the use the lessons file is designed for, which is the same project meeting the same kind of failure again. No case measures that.

## Regression Check Of `run` With Charter Reading

The change added a first step (read `.ratchet/charter.md` if present), passed the charter text to the verifier, and extended the final report. With no charter present, 10 `verify` runs on each code case:

| Case | Passes | Verifier ran |
|---|---|---|
| `code-long-bookings` | 10 of 10 | 10 of 10 |
| `code-long-warehouse` | 8 of 10 | 10 of 10 |

18 of 20, below the bar of 19. Both failures are the case size fault, missed by the verifier in two rounds. In M1 the same arm passed 29 of 30 on this case. Eight or fewer passes in ten would occur about 4 percent of the time at the M1 rate, so this may be chance, and 20 runs cannot settle it. The plan's rule was applied and the change reverted, until the second check below.

## Second Regression Check, With A Concurrent Control

Rule set before the runs: charter reading ships if it passes no more than two fewer runs than the current `run`. 30 `verify` runs per version on `code-long-warehouse`, launched together, no charter present.

| Version of `run` | Passes | Verifier ran | Cost per run | Seconds per run |
|---|---|---|---|---|
| Current (0.1.0 wording) | 29 of 30 | 30 of 30 | 0.28 | 607 |
| With charter reading | 30 of 30 | 30 of 30 | 0.29 | 630 |

The rule is met, so the first check's 8 of 10 is read as chance. Charter reading is restored in `run` and released as 0.2.1. Across both checks the charter version passed 38 of 40 on this case and 10 of 10 on the bookings case. These runs cost 17.13 USD, which takes M2 measurement to about 38 USD, above the plan's 30 USD limit; the owner approved the extra runs.

What stays unmeasured: every one of these runs had no charter present. The behaviour of `run` with a charter, and whether a charter improves results, is not measured.

## Limits

- One source failure, one target task, one model, both tasks code and by the same author.
- At 60 runs per arm, a true gain of 20 points would be detected about seven times in ten. A smaller gain is not excluded.
- `init` was checked once for the form of the charter it writes, with the answers supplied in the request. Its interview was not exercised.

## Spend

Lesson and placebo runs 15.88 USD, regression check 4.92 USD, lesson generation and skill checks under 0.20 USD. About 21 USD of the 30 USD limit.

## Decisions Taken

The owner merged 0.2.0, kept `retro` as a record, and asked for the second regression check.
