---
name: init
description: Write the project charter that states the goal, the deliverable and how the result will be checked. Use only when the user invokes ratchet init by name.
---

# Init

The charter is `.ratchet/charter.md`. If it exists, show it, ask what to change, and change only that.

1. Read the workspace before asking anything: existing documents, any checks the work already declares, and an existing `.ratchet/` directory.
2. Ask the user only what the workspace does not answer. Ask one question at a time, five at most. If the user has already given an answer in the request, do not ask for it again.
3. Write the charter with these four sections, in this order:

```
## Goal

<one paragraph>

## Deliverable

<what will exist when the work is done, and where>

## Acceptance checks

| check | type | how |
|---|---|---|
| <what must be true> | <type> | <how it is checked> |

## Needs approval

- <an action the session must ask about before taking>
```

4. Show the charter and stop. Do not start the work.

Each check has one of five types. Use the strongest type the work allows, in this order:

- `command`: a command runs, and its exit code and output are the evidence.
- `artifact`: a file exists and matches a stated shape.
- `source`: each stated claim is traced to a cited source.
- `rubric`: the result is judged against written criteria.
- `human`: the user signs off.

Under `Needs approval`, always list destructive actions, messages to other people, publishing and spending, unless the user says one of them is approved.
