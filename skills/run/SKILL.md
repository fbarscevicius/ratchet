---
name: run
description: Do a task, then have an independent verifier check the result against the task statement and its source material. Use only when the user invokes ratchet run by name.
---

# Run

1. Do the task the user gave, completely, as you would without this skill.
2. Start the `ratchet:verifier` agent in the foreground and wait for its report. Give it the task statement word for word and the path of the work directory. Give it nothing else: no summary of what you did, no reasoning, and no view of what is correct.
3. For each requirement the verifier reports as not met, read the source passage it cites. If the finding is right, fix the result. If you judge it wrong, note why in one line.
4. If you changed anything, start a new `ratchet:verifier` agent once more with the same inputs and handle its report the same way. Do at most two verification rounds.
5. End with three short lists: what the verifier checked, what you fixed, and what remains unverified.

Do not end your turn before the verifier has reported.
