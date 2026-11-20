---
name: retro
description: Record lessons from the real failures of finished work in the project's lessons file. Use only when the user invokes ratchet retro by name.
---

# Retro

A failure is real when a verifier finding was right, or when the user reports that the result was wrong. Work only from failures of this session's work and from what the user reports. If there is none, say so and stop.

1. Read `.ratchet/lessons.md` if it exists.
2. For each real failure, find what in the way of working let it through. Look at the material that stated the requirement and at the result.
3. If an existing entry already covers the failure, add nothing for it and say which entry covers it.
4. Otherwise append one entry to `.ratchet/lessons.md`, creating the file and directory if needed, in this form:

```
## <short title>

- rule: <what to do next time>
- scope: <the kind of work this applies to>
- reason: <one sentence>
- evidence: <one sentence on what happened, with the file>
```

The rule is about the way of working, not about the subject of the failure. Ask what check, done before finishing, would have caught this failure and others like it in work on a different subject, and state that check as an action to take. Do not name the subject matter of the failure, or any file, identifier or value from the work that failed. Use 60 words at most.

Never edit or remove an earlier entry. Do not fix the failed work. End by listing the entries you added.
