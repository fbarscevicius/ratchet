## Apply the stated default zone to inputs that carry none

- rule: When the spec gives a default for inputs that lack a zone or offset, apply that default in the code and add a test using such an input. Check that every parameter a function accepts is actually used.
- scope: Writing or changing parsers and input handling for times, dates, or other values with a stated default.
- reason: A parameter that is accepted but ignored silently breaks the documented default, and tests that only use explicit values never reveal it.
- evidence: The timestamp parser in bookings/timeutil.py accepted an offset but read zone-less text as a fixed zone, contrary to docs/cli.md.
