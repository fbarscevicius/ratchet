## Test the default zone with a non-zero offset

- rule: When an input may omit its zone, test that case with a non-zero default offset and check the result against the spec's stated default, before finishing.
- scope: any parsing or conversion of times, dates or similar inputs that may arrive without a zone or offset.
- reason: A silent fallback to UTC passes tests that only use explicit zones or the zero offset.
- evidence: bookings/timeutil.py parse_iso read a zoneless time as UTC for the command line, though docs/cli.md says venue local time, and the tests only covered inputs with an explicit offset or Z.
