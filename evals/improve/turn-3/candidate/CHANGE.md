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
