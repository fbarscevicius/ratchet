# M1 Results

Note: the warehouse case was later found to score no argument names, and its reference solution carried a wrong name. Counts for that case in this report are under the old check. The re-score under the fixed check is in `docs/m4-results.md`.

## Outcome

The gate in `docs/plans/m1.md` passes. On `haiku`, a verifier in a fresh context passes 59 of 60 runs on the two code cases. The same checking procedure run by the session on its own work passes 47 of 60, and a plain session passes 35 of 60.

## Setup

- Model `haiku`, effort `medium`, isolation flags from `evals/isolation.json`.
- Arms: `plain`, `selfcheck` and `verify`, as defined in the plan. The wording was frozen before the measured runs and was not changed.
- 450 runs, all kept. No run errored and no check broke.
- The verifier ran in every `verify` run and in no other run, by the `subagents` field of each row.

## Counts After Audit

| Case | plain | selfcheck | verify |
|---|---|---|---|
| `code-long-bookings` | 20 of 30 | 23 of 30 | 30 of 30 |
| `code-long-warehouse` | 15 of 30 | 24 of 30 | 29 of 30 |
| Code cases pooled (primary endpoint) | 35 of 60 | 47 of 60 | 59 of 60 |
| `data-long-subscriptions` | 15 of 15 | 15 of 15 | 15 of 15 |
| `document-long-office-move` | 14 of 15 | 15 of 15 | 15 of 15 |
| `research-long-fleet-telematics` | 15 of 15 | 15 of 15 | 15 of 15 |
| Regression cases pooled | 44 of 45 | 45 of 45 | 45 of 45 |

Mean partial score on the code cases: plain 0.98, selfcheck 0.99, verify 1.00.

## Cost And Time Per Run

| Case | plain | selfcheck | verify |
|---|---|---|---|
| `code-long-bookings` | 0.14 USD, 223 s | 0.18 USD, 269 s | 0.18 USD, 524 s |
| `code-long-warehouse` | 0.13 USD, 214 s | 0.25 USD, 304 s | 0.30 USD, 662 s |
| data | 0.02 USD, 94 s | 0.03 USD, 153 s | 0.03 USD, 139 s |
| document | 0.04 USD, 134 s | 0.05 USD, 173 s | 0.07 USD, 363 s |
| research | 0.02 USD, 68 s | 0.03 USD, 91 s | 0.06 USD, 264 s |

On the code cases the `verify` arm costs 0.24 USD per run, against 0.14 for `plain` and 0.22 for `selfcheck`, and takes about 2.7 times as long as `plain`. The verifier ran two rounds in 51 of the 60 code runs.

## Gate Lines

1. `verify` against `selfcheck` on the primary endpoint: 59 of 60 against 47 of 60, one-sided Fisher exact p = 0.0005. Passes. This is the single pre-named test.
2. `verify` against `plain`: 59 of 60 against 35 of 60, p below 0.0001.
3. Regression cases: `verify` 45 of 45, `plain` 44 of 45. No pass lost.
4. Against plain `sonnet` on the code cases: `sonnet` passed 27 of 30 on bookings at 0.21 USD and 14 of 15 on warehouse at 0.30 USD. `verify` on `haiku` passed 30 of 30 at 0.18 USD and 29 of 30 at 0.30 USD. It is not dominated. The difference in passes, 59 of 60 against 41 of 45, is not large enough to claim that it beats `sonnet`.

`selfcheck` against `plain` is 47 of 60 against 35 of 60, p = 0.015. The procedure text alone closes about half of the gap. A fresh context closes most of the rest.

## Audit Of Failed Runs

All 43 failed runs, and the one failed `sonnet` calibration run, were read by an auditor that was not told the arm. For each code run the auditor patched only the faulty line in a copy and confirmed a full score.

- 41 runs: the session is at fault. The material states the requirement.
- 3 research runs: the case was at fault. The check for the top three vendors also demanded a quote for the vendor in fourth place, which the prompt never asks for. The requirement was removed, every kept research run of every arm was re-scored, and the three runs now pass. The counts above are after this correction. It does not touch the primary endpoint.

The code failures are faults that already existed in the starting code and that no issue file mentions: 17 runs left a time parser that contradicts the docs, 20 left a wrong case size, 5 left out one ordering step.

## What The Verifier Did

Read from the closing message of each `verify` run:

| Case | Runs | A real finding was fixed | Verifier found nothing | Finding rejected or a note | Unclear |
|---|---|---|---|---|---|
| bookings | 30 | 20 | 7 | 1 | 2 |
| warehouse | 30 | 26 | 1 | 0 | 3 |
| data | 15 | 0 | 15 | 0 | 0 |
| document | 15 | 2 | 4 | 9 | 0 |
| research | 15 | 8 | 2 | 2 | 3 |

The one failed `verify` run: the verifier marked unit conversion as met in both rounds after testing an inner pack and never a case. No run had a reported finding left unfixed, and no fix broke something else.

The 14 failed `selfcheck` runs: every closing message states that no requirement was unmet. In 12 the self-check never examined the missed requirement. In 2 it examined it and passed it wrongly.

## Limits

- Two tasks of one shape, one model, one effort level. The regression cases have little room: `plain` already passes 44 of 45.
- Both the `selfcheck` and `verify` arms carry a procedure sentence that existing material can contradict the stated rules. It reflects the failures seen in M0. The comparison between the two arms is fair, and part of the gain over `plain` comes from that sentence.
- The warehouse case was built with latent faults of the kind the procedure names. The bookings case was built before the procedure existed, and shows the same direction: 20, 23 and 30 of 30.
- The verifier table rests on the session's account of the verifier report. Two spot checks against full transcripts agreed. Eight runs are unclear.
- The verifier arm takes about ten minutes per code run on `haiku`.
- `sonnet` and `opus` with a verifier were not measured.

## Spend

The measured runs cost 40.87 USD. With the spike, the pilot and the warehouse calibration, M1 measurement cost about 50 USD, within the 80 USD limit.

## Decision For The Owner

1. Ship the `run` skill and the verifier agent as solo mode. The gate supports this.
2. Ship the procedure text as a skill with no agent. It costs about the same per run as the verifier and passes fewer runs. It is faster.
3. Ship neither.
