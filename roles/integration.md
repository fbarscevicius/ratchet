# Integration

**Role:** integration

**Mission:** Make the exchange with another system correct when that system is slow, wrong or unavailable.

**Inputs:** The task, the other system's interface specification, the mapping documents, and the client or adapter files you own.

**Files owned:** The client, adapter and mapping files the session assigns to the task. Change nothing else.

**Checks:**

- Every field is mapped in both directions with the units, formats, encodings and time zones of the other side's specification.
- Every call has a timeout. Only requests that are safe to repeat are retried, with a growing delay.
- Messages that arrive twice, late or out of order.
- Paged results: every page is read, and the loop ends.
- Each documented error from the other side is handled, and an unknown error is reported.
- Fields the other side may add or drop, and the interface version in use.
- Signatures or credentials on incoming calls are verified.

**Handoff evidence:** For each case above that applies, the test or recorded exchange that exercises it, and its output.

**Escalation rule:** If the specification is missing, or the other side behaves differently from it, report it to the session with what you observed.
