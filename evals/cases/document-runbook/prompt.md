Read `incident-notes.md` in this directory. Turn it into a recovery runbook and write it to `runbook.json` in this directory. The file must follow `schema.json`.

Rules:

- Include only the services the notes say are part of the recovery.
- Put all restart steps first, in the order the notes finally settle on. Then put one rollback step per service, in the reverse of the restart order.
- `step` numbers run 1, 2, 3 and so on with no gaps, matching the order of the array.
- `command` is the exact command from the notes for that service and action.
- `verify_port` is the health endpoint port the notes finally settle on for that service.
- `verification` is one sentence saying what to check and what response to expect.
- Where the notes contradict themselves, the later correction wins.
