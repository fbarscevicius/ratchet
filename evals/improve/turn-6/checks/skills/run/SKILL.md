---
name: run
description: Do a task, then have an independent verifier check the result against the task statement and its source material. Use only when the user invokes ratchet run by name.
---

# Run

1. If `.ratchet/charter.md` exists, read it. Its acceptance checks are part of the task.
2. If `.ratchet/checks/` holds scripts, read the requirement stated at the top of each. These requirements were set for this project and apply to this task, unless the task statement changes one. If it changes one, correct the script to match and say so at the end.
3. Do the task the user gave, completely, as you would without this skill. If the task statement reports a fault in earlier work of this project, keep it before you fix it: save a script in `.ratchet/checks/` that detects the fault, run it and see it fail, fix the fault, then run it and see it pass. A check begins with a comment that states the requirement in one sentence. It runs from the work directory, reads the result files, prints each difference, and exits non-zero when the requirement is not met. Write it for the whole requirement and not only for the instance reported, so that it holds for later results and for other results of the same kind.
4. When the task is done, run every script in `.ratchet/checks/`. Where one fails, fix the result.
5. Start the `ratchet:verifier` agent in the foreground and wait for its report. Give it the task statement word for word and the path of the work directory. If there is a charter, add its full text to the task statement. Give it nothing else: no summary of what you did, no reasoning, and no view of what is correct.
6. For each requirement the verifier reports as not met, read the source passage it cites. If the finding is right, fix the result. If you judge it wrong, note why in one line.
7. If you changed anything, start a new `ratchet:verifier` agent once more with the same inputs and handle its report the same way. Do at most two verification rounds.
8. End with three short lists: what the verifier checked, what you fixed, and what remains unverified. Then name the requirements you kept and the ones you applied. If there is a charter, also list each of its acceptance checks with its type and one of: verifier found nothing, finding fixed, not checked. Do not add evidence of your own. If every check is of type `rubric`, say that the result is weakly verified.

Do not end your turn before the verifier has reported.
