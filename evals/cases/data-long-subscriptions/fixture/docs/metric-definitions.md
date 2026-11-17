# Quarterly review: metric definitions

The review covers **Q3 2026**: from 2026-07-01 00:00:00 UTC inclusive to 2026-10-01 00:00:00 UTC exclusive. Call these instants `Q_START` and `Q_END`. "In the quarter" always means a UTC timestamp `t` with `Q_START <= t < Q_END`. All reported money is US dollars (USD).

## Rules that apply to every metric

1. **Test accounts are out.** Exclude every test account (see `known-issues.md` for the full definition) from every metric, along with all its users, invoices, payments, refunds, tickets and events.
2. **Remove migration duplicates first**, as described in `known-issues.md`, before any count or sum on `invoices` or `payments`.
3. **Effective currency.** The currency of an invoice is its effective currency as defined in `known-issues.md`. A payment or refund uses the effective currency of the invoice it belongs to.
4. **Soft-deleted rows are out** (`users.deleted_at`, `support_tickets.deleted_at` non-empty).
5. **Converting to USD.** Convert each amount at full precision, one row at a time: major units (minor units divided by 10 to the power of the currency exponent) times the `usd_per_unit` rate. The rate is the one with the latest `rate_date` that is on or before the UTC calendar date named by each metric. Sum the converted values and round once, at the end, to the stated precision (round half up). Never round per row.
6. **Rounding and units.** USD amounts, percentages and hours are rounded to 2 decimal places. Counts are integers.
7. **Timestamps** are compared as UTC. Convert `payments.attempted_at_local` to UTC before comparing it with the quarter.
8. **Counted usage events** are those with `event_type` in `login`, `report_run`, `export`, `api_call`. Heartbeats never count as activity. Events of soft-deleted users do not count.

## Billing and cash

**billed_revenue_usd.** Net billed revenue: for every invoice with `status` in `paid`, `open`, `uncollectible` (so `void` and `draft` are excluded) and `issued_at` in the quarter, take `subtotal_minor - discount_minor` (tax excluded), convert to USD at the rate for the UTC date of `issued_at`, and sum.

**billed_revenue_by_type.** The same population and conversion as `billed_revenue_usd`, split by `invoice_type`: keys `subscription`, `proration`, `overage`.

**billed_revenue_by_currency.** The same population and conversion as `billed_revenue_usd`, split by the effective currency of the invoice: keys `USD`, `EUR`, `GBP`, `CAD`, `JPY`. Each value is the USD value of the revenue billed in that currency.

**tax_billed_usd.** For the same population as `billed_revenue_usd`, the sum of `tax_minor` converted to USD at the rate for the UTC date of `issued_at`.

**cash_collected_usd.** For every payment with `status` `succeeded` whose attempt time, converted to UTC, is in the quarter: its `amount_minor` (tax included) converted to USD at the rate for the UTC date of the attempt. Sum. Payments of invoices of any status count, as long as the payment succeeded.

**refunds_usd.** The sum of all refunds whose `refunded_at` is in the quarter, regardless of when the payment or invoice was dated. Each refund is converted at the rate for the UTC date of `refunded_at`.

**refund_count.** The number of refund rows (distinct `refund_id`) in the same population as `refunds_usd`.

**open_receivables_usd.** The total amount (`total_minor`, tax included) of all invoices with `status` `open` and `issued_at` before `Q_END`, from any date in the export, converted to USD at the rate for the UTC date 2026-09-30 (the last day of the quarter), regardless of the invoice's own date.

**top_accounts_by_revenue.** The five accounts with the highest billed revenue in the quarter, where an account's revenue is the sum of its `billed_revenue_usd` invoices rounded to 2 decimals. Order by revenue descending. If two accounts have the same rounded revenue, the account with the smaller `account_id` (string order) comes first. Each entry has `account_id` and `revenue_usd`.

## Customers and recurring revenue

An account is a **paying customer at instant T** if it has at least one `subscription_events` row with `event_ts < T` and the latest such row (by `event_ts`) is not of type `cancel`. An event exactly at T does not count as before T. The **plan at instant T** is the `plan_code` of that latest row.

**active_customers_start.** Paying customers at `Q_START`.

**active_customers_end.** Paying customers at `Q_END`.

**new_customers.** Accounts whose `start` event is in the quarter. Accounts that start and cancel within the quarter are still new customers.

**churned_customers.** Accounts that are paying customers at `Q_START` and are not paying customers at `Q_END`. An account that cancels and reactivates within the quarter did not churn.

**logo_churn_rate_pct.** `churned_customers` divided by `active_customers_start`, times 100.

**Monthly recurring revenue (MRR)** of an account at instant T is 0 if it is not a paying customer at T. Otherwise it is the price of its plan at T from `plans.price_usd_cents` converted to dollars, divided by 12 if the plan is annual (`billing_interval` `annual`).

**mrr_end_usd.** The sum of the MRR of all accounts at `Q_END`.

**mrr_bridge_usd.** Compare each account's MRR at `Q_START` (`s`) and at `Q_END` (`e`) and classify the difference. Keys:
- `new`: sum of `e` over accounts with `s = 0`, `e > 0`, and whose `start` event is in the quarter.
- `reactivation`: sum of `e` over accounts with `s = 0`, `e > 0`, and whose `start` event is before `Q_START`.
- `expansion`: sum of `e - s` over accounts with `s > 0`, `e > s`.
- `contraction`: sum of `e - s` over accounts with `s > 0`, `0 < e < s` (a negative number).
- `churn`: sum of `-s` over accounts with `s > 0`, `e = 0` (a negative number).

**customers_by_plan_family_end.** Paying customers at `Q_END` grouped by the family of their plan at `Q_END`. The families are `starter` (STARTER), `growth` (TEAM and GROWTH, one plan under two names; see `known-issues.md`) and `scale` (SCALE). Keys: `starter`, `growth`, `scale`.

**upgrade_proration_usd.** The prorated charge due for mid-month upgrades. Take every `upgrade` event in the quarter whose new `plan_code` is a monthly plan (ends in `-M`). Let `old` be the `plan_code` on the account's previous `subscription_events` row (previous by `event_ts`). The monthly price difference is `price(new) - price(old)` in dollars. Let `d` be the UTC calendar date of the event, `N` the number of days in that calendar month, and `k` the number of days from `d` to the last day of that month, counting both `d` and the last day (an event on the last day gives `k = 1`). The charge is the price difference times `k / N`. Sum over all such events and convert nothing (the prices are already USD). This is computed from `subscription_events` and `plans`, not summed from `proration` invoices. Upgrades to annual plans give no charge here. Downgrades give no credit.

## Support

The ticket population for all support metrics: tickets of non-test accounts, not soft-deleted, with `opened_at` in the quarter.

**tickets_opened.** The number of tickets in the population.

**median_first_response_hours.** For tickets in the population that have a `first_response_at`, the elapsed hours between `opened_at` and `first_response_at`. Report the median; with an even number of values, the mean of the two middle values.

**sla_breach_pct.** The share of tickets in the population that breached their response target, times 100. The target by `priority`: `urgent` 1 hour, `high` 4 hours, `normal` 24 hours, `low` 72 hours. A ticket breached if its first response took strictly more than the target, or if it has no `first_response_at` (no reply counts as a breach). A reply at exactly the target is not a breach. The denominator is all tickets in the population, answered or not.

## Product usage

**monthly_active_users_sep.** The number of distinct users with at least one counted usage event dated in September 2026 (from 2026-09-01 00:00:00 UTC up to but excluding 2026-10-01 00:00:00 UTC).

**activation_rate_pct.** Among users created in the quarter (`users.created_at` in the quarter), the share that is activated, times 100. A user is activated if at least one counted usage event of that user has `created_at <= event_ts < created_at + 14 days`. The 14-day window is not cut off at `Q_END`: use every event in `usage_events`. The denominator is every user created in the quarter, including those with no events at all.

**events_by_type.** The number of counted usage events dated in the quarter, per type. Keys: `login`, `report_run`, `export`, `api_call`.

**top_accounts_by_usage.** The five accounts with the most counted usage events dated in the quarter. Order by event count descending; if counts are equal, the smaller `account_id` (string order) comes first. Each entry has `account_id` and `events`.
