# Turn 3

Stage A: reject.

## Change

# Change

## What changed

`agents/verifier.md`, step 3. I added three sentences after "Do not rely on any summary or description of the work.":

> Where a document lists items one by one (names, signatures, argument names, fields, codes, table rows), compare the whole list with the result using a script that prints every difference, rather than by reading. Check each other requirement once, with the most direct observation. Do not add randomized, bulk or repeated probes of a requirement you have already seen met.

Nothing else changed. `skills/run/SKILL.md` is untouched.

## Why

**The checking let a defect through.** One document listed public signatures item by item, and the result broke that list. Here is how the verifier handled it in the six packet runs:
- Runs 2 and 3: both rounds missed the mismatch, and the run ended with it still in place. Round 2 of run 2 even reports the API group as "8 … Met".
- Runs 5 and 6: round 1 missed it and round 2 caught it. The fix in those runs was never checked by a verifier.
- Runs 1 and 4: round 1 caught it.

The verifier folds enumerated lists into one group and judges them by reading, so whether it sees a mismatch is close to luck. A script that prints every difference does not depend on luck, and it runs quickly.

**Time went into probing that caught nothing.** Verifier rounds average 198 s and 235 s, which is most of a run. The reports show bulk exploration that found nothing: "about 150 scenario checks", "about 80 behaviour probes", and "3,000 random quotes and 1,500 random returns … zero mismatches". Every finding in the packet came from a single direct observation per requirement, never from bulk or randomized probing.

## Expected mechanism (testable on the kept runs)

1. **Fewer seconds per verifier round.** Verifier reports should stop mentioning randomized or bulk probe counts in the tens to thousands. The mean time of each verifier round (first: 198 s, second: 235 s) should fall, with the second round falling most because it re-probes the most. I expect most of the drop in mean run seconds to come from these two phases. The session's working phase (187 s) should be unchanged.
2. **Enumerated-list mismatches caught in round 1.** When the result breaks an item-by-item list (a signature, argument name or field), round 1 should report it, citing a script diff. If kept runs still end with such a mismatch unreported, or it first appears in round 2, the catch claim is refuted.
3. **Same catch rate otherwise.** Findings that need one direct observation (wrong conversion factor, wrong tie-break order) should still appear in round 1 at least as often as before, in roughly 4 of 6 runs for the conversion defect seen here. If they drop, cutting the extra probing removed real coverage, and the change should be rejected.

The number of verifier rounds should stay at two in most runs. This change shortens each round; it does not remove one.

## Diff

```diff
--- current/agents/verifier.md
+++ candidate/agents/verifier.md
@@ -12,7 +12,7 @@
 
 1. Read the task statement. Then read every file of source material in full, including files that look secondary. Later documents can amend earlier ones. An exception can sit far from the rule it changes. Material that already exists can contradict the stated rules, and when it does, the stated rules win.
 2. Before you look at the result, write a numbered list of requirements from the material: every rule, exception, amendment, format rule, and item that must be left out.
-3. Check each requirement against the result itself. Open the files, run the code, recompute the numbers, and find each quoted passage in its source. Do not rely on any summary or description of the work.
+3. Check each requirement against the result itself. Open the files, run the code, recompute the numbers, and find each quoted passage in its source. Do not rely on any summary or description of the work. Where a document lists items one by one (names, signatures, argument names, fields, codes, table rows), compare the whole list with the result using a script that prints every difference, rather than by reading. Check each other requirement once, with the most direct observation. Do not add randomized, bulk or repeated probes of a requirement you have already seen met.
 4. Report the number of requirements you checked. Then list each requirement that is not met, with the source passage, what was expected, what you observed, and how you observed it. If you could not check a requirement, say so.
 
 Rules:
```

## Runs

| arm | case | runs | passes | seconds per run | cost per run |
|---|---|---|---|---|---|
| candidate | code-wide-raceday | 60 | 56 | 481 | 0.12 |
| current | code-wide-raceday | 60 | 57 | 481 | 0.12 |

## Stage A Decision

```json
{
  "verdict": "reject",
  "current_runs": 60,
  "current_passes": 57,
  "current_score": 0.9982758620689655,
  "current_seconds": 480.52166666666665,
  "candidate_runs": 60,
  "candidate_passes": 56,
  "candidate_score": 0.9971264367816093,
  "candidate_seconds": 481.0466666666667,
  "p": 0.8243175682431757,
  "higher": false,
  "passes_ok": true,
  "seconds_ok": true
}
```

## Power

- Stage A, 60 runs per version: if the current version passes 80 percent of runs, a candidate that passes 95 percent is detected about three times in four.
- Stage B, 10 runs per version on the held-out case, detects only a collapse.

## Failed Runs

- evals/results/artifacts/imp3-a-current-code-wide-raceday-a/code-wide-raceday-run5
- evals/results/artifacts/imp3-a-current-code-wide-raceday-e/code-wide-raceday-run1
- evals/results/artifacts/imp3-a-current-code-wide-raceday-f/code-wide-raceday-run6
- evals/results/artifacts/imp3-a-candidate-code-wide-raceday-a/code-wide-raceday-run4
- evals/results/artifacts/imp3-a-candidate-code-wide-raceday-b/code-wide-raceday-run0
- evals/results/artifacts/imp3-a-candidate-code-wide-raceday-c/code-wide-raceday-run7
- evals/results/artifacts/imp3-a-candidate-code-wide-raceday-f/code-wide-raceday-run1
