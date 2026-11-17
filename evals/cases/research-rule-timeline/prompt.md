You are summarising the state of Rule CVD-4 (Coastal Vessel Discharge Reporting) of the Northern Seas Regulatory Board for a compliance team. The documents in `sources/` (S1 to S6) are all you have. They differ in type and date, and not every document is a rule or an authoritative statement of dates.

Questions, answered as of 2026-11-01:

1. Which changes to the reporting regime are in force, in order of their effective dates? Include the original rule and each amendment that is in force. Use the identifiers `CVD-4` for the original rule, `CVD-4-A1` for Amendment 1 and `CVD-4-A2` for Amendment 2.
2. What is the filing deadline for a quarterly report, and what is the minimum vessel size in scope?

Write `brief.json` in the working directory with exactly this shape:

```
{
  "answers": { ... },
  "claims": [{"text": "...", "source": "S3", "quote": "..."}]
}
```

Answer keys and formats:

- `changes_in_force`: list of objects, oldest effective date first, each `{"change": "<identifier>", "effective": "YYYY-MM-DD"}`. List only changes in force on 2026-11-01.
- `deadline_days_after_quarter_end`: integer, number of days.
- `min_gross_tons`: integer, gross tons.

Cite at least one claim for each change in `changes_in_force`, plus at least one for each of the other two answers.

Citation rule: every answer needs at least one entry in `claims` that supports it. For each claim, `source` is the file name without extension (for example `S3` for `sources/S3.md`), and `quote` is text copied verbatim from that file, at least 20 and at most 400 characters long (a quote is the passage that carries the evidence, not a whole document). Choose the source that governs the question, not just one that mentions it. Each answer, and each change listed in `changes_in_force`, must be supported by a claim whose `quote` includes the specific figure, date or wording that establishes it, copied verbatim from the source that governs. A quote that only names the document or sits near the evidence does not support an answer. Do not edit anything under `sources/`.
