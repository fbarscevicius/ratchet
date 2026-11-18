## Zone-less input takes the documented default zone

- rule: When input text has no zone, convert it with the default zone the spec documents, and add a test that passes a zone-less value through the public entry point and checks the resulting instant.
- scope: Parsing user-supplied date and time text in command-line or API input where the spec sets a default zone.
- reason: A default-zone parameter can be accepted and then ignored, and only a test on the real entry point shows the wrong default.
- evidence: The parse helper in bookings/timeutil.py accepted an offset but tagged zone-less text as UTC, contrary to docs/cli.md.
