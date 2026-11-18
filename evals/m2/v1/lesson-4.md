## Check that a zone argument is used on zone-less input

- rule: Before passing a zone or offset argument to a helper, read its body and confirm the argument changes the result for input with no zone. Add a test that gives zone-less input with a non-zero offset and asserts the expected instant.
- scope: Parsing or converting dates and times from command-line or user input, in any module
- reason: A helper can accept a zone argument and silently ignore it, so callers pass it and still get the wrong zone.
- evidence: Command-line times with no zone were read as UTC although docs/cli.md says venue local time, because the parse helper ignored the offset argument passed to it (bookings/timeutil.py, bookings/cli.py).
