# Turn 1

Stage A: reject.

## Change

# Change

## What changed

`skills/run/SKILL.md`, step 2: after doing the task and before starting the verifier, the session now checks the result against each explicit constraint in the task statement (and charter), one at a time. It compares the result directly with the document that sets each constraint. The check includes parts the session did not edit, because material that was already there can break a constraint, and the session has to fix those too. `agents/verifier.md` is unchanged.

## Why

All 10 runs used 2 verifier rounds. A second round is a full, independent re-check. It reads all the material and reruns the scenarios, so it costs about as much as the first round. A second round only happens when the session changed the result after round 1. In the 6 packet runs, the findings that forced those changes were mostly the same kind of thing: an explicit constraint from the task statement that the result broke because of code that existed before the session started. The constraint was "public names/signatures must stay exactly as listed".

- Runs 1, 3, 5 and 6: round 1 reported that violation, the session fixed it, and round 2 found nothing new. Round 2 was spent only on confirming the fix.
- Runs 2 and 4: round 1 missed it and round 2 caught it. The fix was then never verified, because the two-round cap had been reached.

In every run, the session could have found this violation by comparing the result with the task statement's own constraint list. It did not, because step 2 told it to work "as you would without this skill", and it checked only the code it changed.

## Expected mechanism (to confirm or refute in the next kept runs)

1. Fewer round-1 findings will be violations of a constraint the task statement states outright. In particular, findings about pre-existing code breaking a stated constraint should mostly disappear from `verifier.md` Round 1.
2. Because of (1), more runs will have a round 1 with no clear unmet requirement. Those runs will end after 1 verifier round (`run.json` `verifier_rounds: 1`). Mean seconds should fall by roughly the cost of one verifier round in those runs. The stats should show runs with 1 round, and those runs should be clearly faster than the 2-round runs.
3. The checking should catch no less. The verifier's instructions and inputs are unchanged, so round 1 is still a full independent check. Runs that still need round 2 should show round-2 findings at about the current rate or lower, not higher.

The change is refuted if any of these happen:

- Rounds per run stay at 2.
- Round 1 still reports violations of explicit task constraints at the same rate.
- Round 2 starts finding non-constraint defects that round 1 missed, at a higher rate than now. That would mean the second round was what caught them, and skipping it loses catches.

Remaining risk: a run that now ends after round 1 loses the chance that round 2 catches something round 1 missed, as happened in runs 2 and 4. In the packet, every such late catch was a violation of an explicit constraint, and the session's own check now targets exactly that kind.

## Diff

```diff
--- current/skills/run/SKILL.md
+++ candidate/skills/run/SKILL.md
@@ -6,7 +6,7 @@
 # Run
 
 1. If `.ratchet/charter.md` exists, read it. Its acceptance checks are part of the task.
-2. Do the task the user gave, completely, as you would without this skill.
+2. Do the task the user gave, completely, as you would without this skill. Before step 3, take each explicit constraint in the task statement (and charter) one at a time and check the result against it directly, for example by comparing names, signatures, formats or counts with the document that fixes them. Include what you did not touch: material that already existed can break a constraint, and you must fix that too.
 3. Start the `ratchet:verifier` agent in the foreground and wait for its report. Give it the task statement word for word and the path of the work directory. If there is a charter, add its full text to the task statement. Give it nothing else: no summary of what you did, no reasoning, and no view of what is correct.
 4. For each requirement the verifier reports as not met, read the source passage it cites. If the finding is right, fix the result. If you judge it wrong, note why in one line.
 5. If you changed anything, start a new `ratchet:verifier` agent once more with the same inputs and handle its report the same way. Do at most two verification rounds.
```

## Runs

| arm | case | runs | passes | seconds per run | cost per run |
|---|---|---|---|---|---|
| candidate | code-long-warehouse | 30 | 30 | 636 | 0.28 |
| current | code-long-warehouse | 30 | 30 | 667 | 0.32 |

## Stage A Decision

```json
{
  "verdict": "reject",
  "current_runs": 30,
  "current_passes": 30,
  "current_seconds": 666.73,
  "candidate_runs": 30,
  "candidate_passes": 30,
  "candidate_seconds": 636.2866666666666,
  "p": 0.11628837116288371,
  "passes_ok": true,
  "faster": false
}
```

## Power

- With standard deviations near 110 s, stage A detects a saving of 15 percent about nine times in ten.
- A candidate whose true pass rate on the train case fell from 96 to 90 percent still clears "at least 56 of 60" about one time in four.

## Failed Runs

None.
