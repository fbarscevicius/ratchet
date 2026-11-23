# M5 Results: Saved Checks

## Outcome

- The test of saved checks did not run. Three sequence cases, the third built to be harder, were all too easy to show a difference, and the plan stops the milestone at that point.
- The plugin's instruction files are unchanged since v0.2.1. The candidate edit stays in `evals/improve/turn-5/candidate/`, unmeasured.
- The eval runner can now run a case that is a sequence of tasks in one work directory.
- A task split into three small releases is easy for `haiku`: a plain session passed every checkpoint of every release in 10 of 10 sequences.

All measured runs: model `haiku`, effort `medium`, every run kept.

## The Idea

Each `/ratchet:run` starts from nothing. The candidate edit keeps every confirmed verifier finding as an executable script in `.ratchet/checks/`. Later runs in the same project execute those scripts before the verifier starts, and the verifier is told to ignore them. The edit changes steps 3, 5 and 7 of `skills/run/SKILL.md` and adds one rule to `agents/verifier.md`. It was written by hand and committed before any case existed.

## The Runner

`case.json` may carry a `prompts` list in place of one `prompt.md`. A run of such a case copies the fixture once. For each step it copies `steps/<k>/` over the work directory, starts a fresh session with prompt k, and runs `check.py <work> --step k`. `--wipe-between-steps PATH` deletes a path before each step after the first.

The row of a sequence run carries `steps` (the result of each step), `final_score`, and `score`: 1 minus the checkpoints that fail after the last step and did not fail after the first, divided by the checkpoints scored at the last step. The first step is the same in every arm, so `score` counts only what happens after it.

## The Cases

Two authors who had seen neither the edit nor the plan wrote one case each from the same spec: a Python package, three releases, later releases changing code that earlier ones touched, one rule amended in release 3, and latent faults where the starting code contradicts a document and no issue says so.

| Case | Checkpoints at step 3 | Latent faults in the starting code |
|---|---|---|
| `code-seq-library` | 32 | a loan period, a renewal limit, the order of a cap and a discount, an age boundary |
| `code-seq-clinic` | 30 | an appointment length, a booking horizon, a sort order, a closing-time boundary |

## Calibration

The rule, fixed in advance: a case is usable when the current plugin ends 40 to 70 percent of 30 sequences with `score` 1.0. Outside the band the two cases swap roles. If neither fits, the milestone stops.

| Case | Arm | Sequences | `score` 1.0 | All three steps passed | Seconds per sequence | Cost per sequence |
|---|---|---|---|---|---|---|
| Library | Plain session | 5 | 5 | 5 | 407 | 0.11 USD |
| Library | `/ratchet:run` | 30 | 30 | 30 | 988 | 0.21 USD |
| Clinic | Plain session | 5 | 5 | 5 | 408 | 0.12 USD |
| Clinic | `/ratchet:run` | 30 | 30 | 30 | 1,109 | 0.26 USD |

No checkpoint failed at any step of any of the 70 sequences. Both cases are at 100 percent, above the band, so neither can show a gain. The milestone stopped here. The pilot, turn 5 and the check-quality scoring did not run.

Sequences of `/ratchet:run` in which a step needed one verifier round only:

| Case | Step 1 | Step 2 | Step 3 |
|---|---|---|---|
| Library | 26 of 30 | 24 of 30 | 22 of 30 |
| Clinic | 8 of 30 | 22 of 30 | 26 of 30 |

On the clinic case the verifier reported something in 22 of 30 first steps. A plain session reached the same full marks without it.

## Why The Cases Had No Room

The spec asked for releases about a third of the size of the `code-wide-raceday` task. That case already left little room: the current plugin passed 57 of 60 runs. A third of it left none, for the plugin or for a plain session.

The one case with room is `code-long-warehouse`, where the current plugin passes about 71 percent of runs and a plain session none. Its room comes from one wrong argument name in a list of 15 signatures and one wrong constant, in a task with long documents. The sequence cases have faults of the same classes in short documents, and `haiku` found all of them every time.

The measurement also cannot say anything about saved checks either way. No candidate sequence was run.

## Retry With A Harder Case

Run with the owner's go-ahead, under a rule added to `docs/plans/m5.md` before launch. A third author, who had seen neither the edit nor the plan, wrote `code-seq-exams`: three releases of about the size of the warehouse task, listings of 15 to 41 entries that grow in every release, 39 checkpoints at step 3, and ten latent faults. Four fall due at release 1. Three each fall due at releases 2 and 3, in code that only the newly arrived documents cover: an argument name in a long listing, a value in a long table, a boundary stated in one sentence. The spec for this case was written with knowledge of the edit.

The rule: 10 sequences with the current plugin first, and with 0 or 10 of them at `score` 1.0 the retry stops.

| Arm | Sequences | `score` 1.0 | All three steps passed | Seconds per sequence | Cost per sequence |
|---|---|---|---|---|---|
| `/ratchet:run` | 10 | 10 | 10 | 2,139 | 1.73 USD |

Every sequence scored 39 of 39. The retry stopped here. Verifier rounds: two in 9 of 10 first steps, one in 9 of 10 second steps, two in 9 of 10 third steps.

## What This Says

- Across three cases and 70 sequences, the current plugin left no fault in place after any release. Saved checks are meant to catch what a later run would miss, and on these cases later runs miss nothing.
- The harder case cost the plugin six times as much as the easier ones and it still ended clean. The verifier found the late faults each time the documents that covered them arrived.
- The warehouse case stays the only one with room, and its room did not carry over to a sequence built to the same recipe. The reason is not known. The warehouse task may be hard for a cause other than the two faults it is failed on.
- Saved checks remain untested. No candidate sequence was run, so there is no evidence for or against them. On `haiku` with these cases there is no failure for them to remove.

## Limits

- Three cases, one model. On a weaker model, or with larger releases, the same cases might leave room.
- The first two cases were calibrated on 35 sequences each. The upper end of a 95 percent interval for a failure rate seen 0 times in 30 is about 10 percent. The third case had 10 sequences, where the same bound is about 26 percent, so its true share of clean sequences could still lie in the band's upper part. The rule stopped it all the same.
- No plain session was run on the third case.

## Spend

| Item | Sessions | USD at list price |
|---|---|---|
| Library calibration, 35 sequences | 105 | 6.91 |
| Clinic calibration, 35 sequences | 105 | 8.41 |
| Exams calibration, 10 sequences | 30 | 17.30 |
| Total | 240 | 32.62 |

The runs used the Claude Code login. The limit was 1,500 sessions.
