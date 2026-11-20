# M3 Results: The Improvement Loop

Note: the warehouse case was later found to score no argument names, and its reference solution carried a wrong name. Counts for that case in this report are under the old check. The re-score under the fixed check is in `docs/m4-results.md`.

## Outcome

The loop works end to end and ran two real turns. Both proposed edits were rejected at stage A by the rule fixed in advance: neither made a run faster by a margin the test could tell from noise. The plugin files are unchanged.

The second edit did one useful thing the rule does not score: it made the verifier catch a contradiction between the documents and the code more often. That finding, and a gap it exposed in the warehouse case, are below under "Decisions For The Owner".

## What A Turn Does

`python3 tools/improve.py {packet,propose,measure,decide} N`:

1. `packet` copies six kept runs of the current version on the train case: the task, the work directory, the verifier's reports and the closing message. No check output and no pass or fail result.
2. `propose` runs one session on `opus` in a temporary directory with no shell. It reads the packet and the two instruction files, makes one edit, and writes the mechanism it expects.
3. `measure` launches the current and the candidate version together, 30 runs each.
4. `decide` applies `evals/improve/rule.json` and writes `evals/improve/turn-<n>/report.md`.

The tool never runs git. All runs: model `haiku`, effort `medium`, case `code-long-warehouse`.

## Turn 1

Edit, added to step 2 of `skills/run/SKILL.md`:

"Before step 3, take each explicit constraint in the task statement (and charter) one at a time and check the result against it directly, for example by comparing names, signatures, formats or counts with the document that fixes them. Include what you did not touch: material that already existed can break a constraint, and you must fix that too."

Claimed mechanism: the session finds stated-constraint violations itself, so more runs end after one verifier round.

| Version | Passes | Seconds per run | Cost per run | Runs with one verifier round |
|---|---|---|---|---|
| Current | 30 of 30 | 667 | 0.32 USD | 0 |
| Candidate | 30 of 30 | 636 | 0.28 USD | 4 |

Permutation p = 0.12. Rejected. The mechanism held where it happened: the four one-round runs took 480 s. It happened in 4 of 30 runs.

## Turn 2

The proposer was given turn 1's edit and result, and this table of where the time goes in the current version (from transcript timestamps, 30 runs):

| Phase | Seconds |
|---|---|
| Session works before the first verifier | 187 |
| First verifier | 198 |
| Session handles the report and fixes | 21 |
| Second verifier | 235 |
| Closing message | 26 |

Edit, added to step 3 of `agents/verifier.md`:

"Where a document lists items one by one (names, signatures, argument names, fields, codes, table rows), compare the whole list with the result using a script that prints every difference, rather than by reading. Check each other requirement once, with the most direct observation. Do not add randomized, bulk or repeated probes of a requirement you have already seen met."

Claimed mechanism: each verifier round gets shorter, the round count stays at two, and list mismatches are caught in round 1.

| Version | Passes | Seconds per run | Cost per run | Runs with one verifier round | First verifier, seconds | Second verifier, seconds |
|---|---|---|---|---|---|---|
| Current | 29 of 30 | 591 | 0.26 USD | 5 | 190 | 221 |
| Candidate | 30 of 30 | 615 | 0.28 USD | 1 | 160 | 210 |

Permutation p = 0.75. Rejected. The first verifier round did get 30 s shorter, as claimed. The run did not, because the candidate's verifier found something in 29 of 30 runs and so a second round followed almost every time, against 25 of 30 for the current version.

The catch claim held. The starting code names an argument `order_id_` where `docs/api.md` lists `order_id`. Runs that ended with the wrong name still in place:

| Stage | Current | Candidate |
|---|---|---|
| Turn 1 | 5 of 30 | 8 of 30 |
| Turn 2 | 11 of 30 | 3 of 30 |

This count was made after the fact and was not a pre-named test.

## Other Findings

- The same version measured 667 s in turn 1 and 591 s in turn 2. The shift between sessions is larger than either edit's effect. Only arms launched together can be compared.
- Across the 130 runs of both turns, 120 had two verifier rounds and all 120 passed. Ten had one round and nine passed. The one failure is a one-round run in which the verifier found nothing: the known wrong case size, the same miss recorded in M1.
- The second verifier round costs about a third of a run and follows a fix that takes 21 s. Neither proposer touched it, since the guard sentence "Give it nothing else" forbids telling the second verifier what changed.
- The hidden check of the warehouse case does not test argument names, and the reference solution carries the same wrong name as the starting code. The verifier is right by the documents, and the case does not score it.

## What The Loop Does Not Do

- It has one train case. An edit that fits that case and no other is caught only in stage B, which no turn reached.
- Its guard against a moderate loss in passes is weak. A candidate whose true pass rate fell from 96 to 90 percent would still clear the stage B bar about one time in four.
- It can detect a saving of about 15 percent in seconds nine times in ten. Smaller savings read as noise.
- It does not merge. A promote verdict is a recommendation with a diff, and the owner decides.
- The phase table for turn 2 was computed by hand and passed in a history file. `packet` does not yet produce it.

## Spend

| Item | USD |
|---|---|
| Baseline, 10 runs | 3.11 |
| Proposer, two sessions | 0.94 |
| Stage A, turn 1 | 18.05 |
| Stage A, turn 2 | 16.27 |
| Total | 38.37 |

The limit was 60 USD.

## Decisions For The Owner

1. Fix the warehouse case: correct the argument names in the reference solution and add a check for them. Every kept warehouse run would then be re-scored, and the pass counts in the M1 and M2 reports would fall for runs that left the wrong name. This creates room on passes, which the loop needs more than it needs a time objective.
2. After that fix, run the loop with the `passes` objective. Turn 2's edit is the first candidate: it cut the runs that left the wrong name from 11 to 3 of 30.
3. Decide whether the second verifier may be told what changed. It is the largest single cost in a run, and the current guard puts it out of the proposer's reach.
