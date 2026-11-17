---
name: run
description: Runs a task and then has an independent verifier check it; use only when the user asks for ratchet run by name.
---

1. Do the task the user gave.
2. Spawn the `ratchet:verifier` agent with a short message describing what you did.
3. Print the agent's reply verbatim as the last line of your answer.
