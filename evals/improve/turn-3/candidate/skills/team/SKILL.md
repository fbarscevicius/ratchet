---
name: team
description: Split a task into parts that makers do at the same time under role contracts, then have an independent verifier check the whole result. Use only when the user invokes ratchet team by name.
---

# Team

1. If `.ratchet/charter.md` exists, read it. Its acceptance checks are part of the task.
2. Read the task and all the material yourself. Split the work into tasks. A task has a one-paragraph statement, one role, and the files it owns. Two tasks never own the same file. A file that several tasks need to change, and every requirement that spans tasks, stays with you.
   To choose a role, list the role contracts in `.ratchet/roles/` in the project and in `${CLAUDE_PLUGIN_ROOT}/roles/`. The contract for a role is `.ratchet/roles/<role>.md` if that file exists, otherwise `${CLAUDE_PLUGIN_ROOT}/roles/<role>.md`.
3. If the work does not split into at least two tasks with separate files, say so. Then read `${CLAUDE_PLUGIN_ROOT}/skills/run/SKILL.md` and follow the `run` skill instead.
4. Start one `ratchet:maker` agent per task, all in one message so they run at the same time, in the foreground. Start six at most. If there are more tasks, merge tasks until there are six. Give each maker the task statement word for word, its own task, the full text of its role contract, the files it owns and the path of the work directory.
5. When all makers have reported, compare the files each maker says it changed with the files it owned, and inspect any file that was changed by a maker that did not own it. If a maker failed or did not finish, do its task yourself. Then do the work you kept: the shared files, the requirements that span tasks, and what the makers flagged. Run the full checks.
6. Verify the whole result exactly as the `run` skill does. Start the `ratchet:verifier` agent in the foreground and wait for its report. Give it the task statement word for word and the path of the work directory. If there is a charter, add its full text to the task statement. Give it nothing else: no summary of what you or the makers did, no task split, no reasoning, and no view of what is correct.
   For each requirement the verifier reports as not met, read the source passage it cites. If the finding is right, fix the result. If you judge it wrong, note why in one line. If you changed anything, start a new `ratchet:verifier` agent once more with the same inputs and handle its report the same way. Do at most two verification rounds.
7. End with three short lists: what the verifier checked, what you fixed, and what remains unverified. If there is a charter, also list each of its acceptance checks with its type and one of: verifier found nothing, finding fixed, not checked. Do not add evidence of your own. If every check is of type `rubric`, say that the result is weakly verified. Then list the tasks with the role of each. End with one line stating that role contracts are unmeasured.

Do not end your turn before the verifier has reported.
