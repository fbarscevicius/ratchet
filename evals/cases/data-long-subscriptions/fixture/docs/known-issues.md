# Known data issues log

Newest entries last. Each entry says whether it is **active** (the data still has the problem and the rule below must be applied) or **resolved** (the problem was fixed in the data and nothing needs to be done).

## KI-01 Billing migration loaded rows twice (active)

On 2026-08-14 the billing migration was re-run and loaded every `invoices` row whose `issued_at` is from 2026-08-11 00:00:00 UTC up to but excluding 2026-08-14 00:00:00 UTC a second time. The same happened to every `payments` row whose attempt time, converted to UTC, is in the same window. The second copy has the same ids and the same values as the first and `loaded_batch = 'mig2'`; the first copy has `loaded_batch = 'orig'`. Keep exactly one row per `invoice_id` and per `payment_id`. Refunds were not affected and are loaded once.

## KI-02 Test accounts not all flagged (active)

Before the `is_test` flag existed, the QA team created accounts without it. A **test account** is an account with `is_test = 1`, or an account whose `billing_email` ends with `@qa.brightloop.example`, or both. Some QA accounts have `is_test = 0`.

## KI-03 Wrong invoice currency for Canadian accounts (active)

From the start of the export until 2026-07-15 00:00:00 UTC (exclusive), the billing system wrote `currency = 'USD'` on the invoices of every account billed in CAD, although the amounts on those invoices are in Canadian dollars. The amounts themselves are correct and in CAD minor units. The **effective currency** of an invoice is `accounts.billing_currency` of its account. It always equals `invoices.currency` for invoices issued from 2026-07-15 00:00:00 UTC on. Use the effective currency everywhere (it also changes the rate and the exponent that apply).

## KI-04 Plan TEAM renamed to GROWTH (active)

On 2026-08-15 00:00:00 UTC the plan name TEAM was changed to GROWTH. The price did not change. `subscription_events` rows written before that moment carry `TEAM-M` or `TEAM-A`; rows written from that moment on carry `GROWTH-M` or `GROWTH-A`. History was not rewritten, so one account can show TEAM on an older row and GROWTH on a newer one. Both names are the same plan. Treat TEAM and GROWTH as one plan with the family name `growth`. A change from `TEAM-M` to `GROWTH-M` is not an upgrade or downgrade.

## KI-05 EMEA ticket response times in local time (resolved)

Between 2026-05-02 and 2026-06-26 the `first_response_at` of EMEA tickets was stored in central European local time instead of UTC. The 2026-07-05 backfill rewrote every affected row in UTC. All timestamps in `support_tickets` are UTC today. No adjustment is needed.

## KI-06 JPY exchange rates published per 100 yen (resolved)

JPY rows in `fx_rates` dated before 2026-07-09 had been published per 100 yen. They were reloaded on 2026-07-09 with correct per-yen values. The table is correct for every date. No adjustment is needed.

## KI-07 Heartbeat events (active)

The desktop client sends a `heartbeat` event in the background. These events are in `usage_events` and are not user activity. See `metric-definitions.md` for how usage is counted.

## KI-08 Draft invoices in the export (active)

Invoices with `status = 'draft'` appear in the export with `issued_at` set to the planned send date. They have not been sent to customers.
