# Change

## What changed

`skills/run/SKILL.md`: a new step 3 runs every script in `.ratchet/checks/` after the task is done and before the verifier starts. Step 5 (handling findings) now saves a script for each confirmed finding that a script can detect, written to fail before the fix and pass after. The closing names the checks run and added.

`agents/verifier.md`: one new rule tells the verifier not to read or run `.ratchet/checks/`, so the author's scripts cannot stand in for its own observation.

This candidate was written by hand, not by the proposer.

## Why

Every run starts from nothing. A finding that was fixed once leaves no trace, so a later task in the same project can bring the same fault back, and the verifier has to find it again by reading. Across the kept runs the verifier misses a known fault in roughly one run in four.

## Expected mechanism (testable on the kept runs)

1. In a first task, each confirmed finding that a script can detect leaves one script in `.ratchet/checks/`.
2. In later tasks of the same project, a saved check fails after the session has done the task and before the verifier starts, and the session fixes that fault before round 1.
3. Later tasks end with fewer faults in place. If persistence is the cause, the same candidate with `.ratchet/checks/` deleted between tasks does worse.
4. The verifier's reports do not mention `.ratchet/checks/`.
