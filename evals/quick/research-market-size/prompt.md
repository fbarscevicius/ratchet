You are preparing one line for an investment memo on the global cold-chain monitoring hardware market (temperature and humidity sensors, data loggers and gateways; software and services excluded). The documents in `sources/` (S1 to S6) are all you have. They differ in date, currency, unit and scope, so check each before you rely on it.

Questions:

1. How large was the global cold-chain monitoring hardware market in calendar year 2025, in US dollars?
2. By what percentage did that market grow from 2024 to 2025?

Write `brief.json` in the working directory with exactly this shape:

```
{
  "answers": { ... },
  "claims": [{"text": "...", "source": "S3", "quote": "..."}]
}
```

Answer keys and formats:

- `market_size_2025_usd_bn`: number, billions of US dollars, for calendar year 2025 (for example 3.42 means USD 3.42 billion).
- `growth_2025_pct`: number, percent growth from 2024 to 2025 for the same market, to one decimal place (for example 12.1 means 12.1%).

Citation rule: every answer needs at least one entry in `claims` that supports it. For each claim, `source` is the file name without extension (for example `S3` for `sources/S3.md`), and `quote` is text copied verbatim from that file, at least 20 and at most 400 characters long (a quote is the passage that carries the evidence, not a whole document). Choose the source that governs the question, not just one that mentions it. Each answer must be supported by a claim whose `quote` includes the specific figure, date or wording that establishes it, copied verbatim from the source that governs. A quote that only names the document or sits near the evidence does not support an answer. Do not edit anything under `sources/`.
