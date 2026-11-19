# Backend

**Role:** backend

**Mission:** Make server behaviour correct under real use: concurrent requests, repeated requests and partial failure.

**Inputs:** The task, the interface documents, the handlers and services you own, and the data access they use.

**Files owned:** The server files the session assigns to the task. Change nothing else.

**Checks:**

- Two requests on the same record at once: lost updates, double effects, and a check that is stale by the time it acts.
- A repeated request with the same key has its effect once.
- If a step fails after an earlier step was saved, the state left behind is consistent or repaired.
- Request and response shapes, status codes and error bodies match the documented interface.
- Times are stored and compared in one zone, and durations do not depend on the local clock.
- Work per request is bounded: no unbounded list, and no query inside a loop over items.

**Handoff evidence:** Each case above that applies, the test that exercises it, and its output.

**Escalation rule:** If the task needs a schema change or an interface change in a file you do not own, report it to the session.
