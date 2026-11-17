You are preparing the Q3 2026 quarterly business review for Brightloop, a subscription software company. The current directory holds a raw export of its billing, support and usage systems: ten CSV files and a `docs/` folder with three documents (`data-dictionary.md`, `metric-definitions.md`, `known-issues.md`). Compute the review metrics from the CSV files and write them to `review.json` in the current directory.

The documents are the specification. `metric-definitions.md` defines every metric precisely, `data-dictionary.md` describes every table and column, and `known-issues.md` says which data problems you must correct for and which are already resolved. Read all three before you compute anything. Every rule you need is in those documents or in this message.

Quarter: Q3 2026, 2026-07-01 00:00:00 UTC inclusive to 2026-10-01 00:00:00 UTC exclusive. Reporting currency: USD.

Output: `review.json` is one JSON object with exactly the 25 keys below, with these types. Money values are USD numbers rounded to 2 decimal places. Percentages and hours are numbers rounded to 2 decimal places. Counts are integers. Rounding is done once at the end, never per row.

Scalar metrics (numbers):
- `billed_revenue_usd`, `tax_billed_usd`, `cash_collected_usd`, `refunds_usd`, `open_receivables_usd` (USD)
- `refund_count`, `active_customers_start`, `active_customers_end`, `new_customers`, `churned_customers`, `tickets_opened`, `monthly_active_users_sep` (counts)
- `logo_churn_rate_pct`, `sla_breach_pct`, `activation_rate_pct` (percentages, 0 to 100)
- `mrr_end_usd`, `upgrade_proration_usd` (USD)
- `median_first_response_hours` (hours)

Breakdown objects (each has exactly these keys, values are numbers):
- `billed_revenue_by_type`: keys `subscription`, `proration`, `overage` (USD)
- `billed_revenue_by_currency`: keys `USD`, `EUR`, `GBP`, `CAD`, `JPY` (USD value of revenue billed in each currency)
- `mrr_bridge_usd`: keys `new`, `reactivation`, `expansion`, `contraction`, `churn` (USD; contraction and churn are negative)
- `customers_by_plan_family_end`: keys `starter`, `growth`, `scale` (counts)
- `events_by_type`: keys `login`, `report_run`, `export`, `api_call` (counts)

Ordered lists (arrays of exactly 5 objects, best first, ties broken as stated in `metric-definitions.md`):
- `top_accounts_by_revenue`: objects `{"account_id": "A00000", "revenue_usd": 0.0}`
- `top_accounts_by_usage`: objects `{"account_id": "A00000", "events": 0}`

Your numbers are compared with a tolerance of 0.02 for non-integer values; counts must match exactly. Keys and list order must match exactly. Shape example (the values here are not real):

```json
{"billed_revenue_usd": 1234.56, "refund_count": 7, "billed_revenue_by_type": {"subscription": 1.0, "proration": 2.0, "overage": 3.0}, "top_accounts_by_usage": [{"account_id": "A00001", "events": 12}]}
```
