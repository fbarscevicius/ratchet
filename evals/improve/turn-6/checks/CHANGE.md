# Turn 6 Candidate: checks

Written by hand, before the case existed.

When the task statement reports a fault in earlier work of the project, the session keeps the requirement as an executable script in `.ratchet/checks/` before it fixes the fault. Later runs read what was kept before the task and apply it after the task and before the verifier.

The two candidates of this turn differ only in what is kept and how it is applied. Both add one rule to `agents/verifier.md`: the verifier does not read `.ratchet/`.

Claimed mechanism: a fault that a person reported once does not come back in a later task of the same project, in the same result or in another result of the same kind.
