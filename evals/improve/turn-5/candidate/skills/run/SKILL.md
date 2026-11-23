---
name: run
description: Do a task, then have an independent verifier check the result against the task statement and its source material. Use only when the user invokes ratchet run by name.
---

# Run

1. If `.ratchet/charter.md` exists, read it. Its acceptance checks are part of the task.
2. Do the task the user gave, completely, as you would without this skill.
3. If `.ratchet/checks/` holds scripts, run every one now. For each that fails, read the requirement stated at its top and the source passage it cites. If the result breaks the requirement, fix the result. If the source now says something else, correct the script to match the source and say so at the end.
4. Start the `ratchet:verifier` agent in the foreground and wait for its report. Give it the task statement word for word and the path of the work directory. If there is a charter, add its full text to the task statement. Give it nothing else: no summary of what you did, no reasoning, and no view of what is correct.
5. For each requirement the verifier reports as not met, read the source passage it cites. If you judge the finding wrong, note why in one line. If it is right and a script can detect it, save that script in `.ratchet/checks/` before you fix the result: run it and see it fail, fix the result, then run it and see it pass. A check begins with a comment that states the requirement and cites the source passage. It runs from the work directory, prints each difference, and exits non-zero when the requirement is not met. Write it for the whole requirement and not only for the instance found: where the source lists items one by one, the check reads the list from the source each time it runs. If the finding is right and no script can detect it, fix the result.
6. If you changed anything, start a new `ratchet:verifier` agent once more with the same inputs and handle its report the same way. Do at most two verification rounds.
7. End with three short lists: what the verifier checked, what you fixed, and what remains unverified. Then name the saved checks you ran and the checks you added. If there is a charter, also list each of its acceptance checks with its type and one of: verifier found nothing, finding fixed, not checked. Do not add evidence of your own. If every check is of type `rubric`, say that the result is weakly verified.

Do not end your turn before the verifier has reported.
