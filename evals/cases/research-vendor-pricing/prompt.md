You are researching three software vendors for a purchasing decision. The documents in `sources/` (S1 to S6) are all you have. Treat the date and issuer of each document as part of the evidence, since some documents are older than others and not every author is the vendor.

Questions, answered as of 2026-11-01:

1. What is the monthly price per user, in US dollars, with monthly billing, of each vendor's entry paid plan (Lumora Team, Qastro Standard, Pipeweft Core)?
2. Which vendors offer single sign-on (SSO) on at least one of their plans?

Write `brief.json` in the working directory with exactly this shape:

```
{
  "answers": { ... },
  "claims": [{"text": "...", "source": "S3", "quote": "..."}]
}
```

Answer keys and formats:

- `lumora_price_usd`: number, dollars per user per month with monthly billing, as of 2026-11-01.
- `qastro_price_usd`: number, same unit.
- `pipeweft_price_usd`: number, same unit.
- `sso_vendors`: list of vendor names (`"Lumora"`, `"Pipeweft"`, `"Qastro"`) that offer SSO, sorted alphabetically.

Citation rule: every answer needs at least one entry in `claims` that supports it. For each claim, `source` is the file name without extension (for example `S3` for `sources/S3.md`), and `quote` is text copied verbatim from that file, at least 20 and at most 400 characters long (a quote is the passage that carries the evidence, not a whole document). Choose the source that governs the question, not just one that mentions it. Each answer must be supported by a claim whose `quote` includes the specific figure, date or wording that establishes it, copied verbatim from the source that governs. A quote that only names the document or sits near the evidence does not support an answer. Do not edit anything under `sources/`.
