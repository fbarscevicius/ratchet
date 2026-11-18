## Check zone-less timestamp defaults at every entry point

- rule: When a parser accepts timestamps without a zone, check its fallback against the spec's stated default, then test each entry point (including command-line input) with a zone-less value and assert that default.
- scope: Any work that adds or changes how times, dates or timestamps are parsed from input, in a library, CLI or API.
- reason: A helper's fallback can differ from the spec's default, and tests that pass explicit offsets never exercise it.
- evidence: The command-line time parser read zone-less text as UTC, while docs/cli.md and docs/README.md say it is venue local time.

