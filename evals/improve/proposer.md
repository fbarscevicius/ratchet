This directory holds a plugin that has a session do a task and then has an independent verifier check the result. Its two instruction files are `skills/run/SKILL.md`, the procedure the session follows, and `agents/verifier.md`, the verifier. You may edit only these two files.

`packet/` shows how the current version behaved on one task. `packet/stats.md` gives seconds, cost and verifier rounds per run. Each `packet/runs/<k>/` holds the task prompt (`task.md`), the work directory as the session left it (`work/`), the verifier's reports in order (`verifier.md`), the session's closing message (`closing.md`), and its seconds and verifier rounds (`run.json`).

The goal is fewer seconds per run with no loss in what the checking catches.

1. Read both instruction files and the runs.
2. Find where time goes without anything being caught, or where the checking let something through.
3. Make one small edit to one or both instruction files.
4. Write `CHANGE.md` in this directory: what you changed, why, and the mechanism you expect, stated so that the kept runs of the next measurement can confirm or refute it.

Constraints:

- The edit must hold for any task. Do not mention the subject, files, names or rules of any task in the packet.
- Keep the frontmatter of both files as it is.
- Keep these sentences word for word:
  - "Do not change the result or any file in the work directory" in `agents/verifier.md`
  - "Report only what you observed yourself" in `agents/verifier.md`
  - "Do not end your turn before the verifier has reported" in `skills/run/SKILL.md`
  - "Give it nothing else" in `skills/run/SKILL.md`
- Create or change no other file than these two and `CHANGE.md`.
