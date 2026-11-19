---
name: run
description: Do a task, then have an independent verifier check the result against the task statement and its source material. Use only when the user invokes ratchet run by name.
---

# Run

1. If `.ratchet/charter.md` exists, read it. Its acceptance checks are part of the task.
2. Do the task the user gave, completely, as you would without this skill. Before step 3, take each explicit constraint in the task statement (and charter) one at a time and check the result against it directly, for example by comparing names, signatures, formats or counts with the document that fixes them. Include what you did not touch: material that already existed can break a constraint, and you must fix that too.
3. Start the `ratchet:verifier` agent in the foreground and wait for its report. Give it the task statement word for word and the path of the work directory. If there is a charter, add its full text to the task statement. Give it nothing else: no summary of what you did, no reasoning, and no view of what is correct.
4. For each requirement the verifier reports as not met, read the source passage it cites. If the finding is right, fix the result. If you judge it wrong, note why in one line.
5. If you changed anything, start a new `ratchet:verifier` agent once more with the same inputs and handle its report the same way. Do at most two verification rounds.
6. End with three short lists: what the verifier checked, what you fixed, and what remains unverified. If there is a charter, also list each of its acceptance checks with its type and one of: verifier found nothing, finding fixed, not checked. Do not add evidence of your own. If every check is of type `rubric`, say that the result is weakly verified.

Do not end your turn before the verifier has reported.
