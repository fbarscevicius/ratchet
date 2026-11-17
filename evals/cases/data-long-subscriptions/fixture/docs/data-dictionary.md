# Brightloop billing warehouse: data dictionary

Brightloop sells team software by subscription. The ten CSV files in the parent directory are a raw export of the billing, support and product-usage systems, taken at 2026-10-16 00:00:00 UTC. Every file has one header row. Empty cells are null. All identifiers are strings.

## General conventions

- Timestamps are `YYYY-MM-DD HH:MM:SS`, in UTC, unless a column below says otherwise. There is no offset suffix.
- Money in `invoices`, `payments` and `refunds` is stored in integer minor units of a currency. The number of decimal digits (the exponent) depends on the currency: USD, EUR, GBP and CAD have exponent 2 (100 minor units make one major unit); JPY has exponent 0 (the stored number is whole yen). Major units = minor units divided by 10 to the power of the exponent.
- `plans.price_usd_cents` is in US cents, always exponent 2.
- Soft deletes: a row in `users` or `support_tickets` with a non-empty `deleted_at` is deleted. The row is kept for audit and is not part of the business. No other table has soft deletes.
- Primary keys are unique within the true data. The export itself can contain repeated rows; see `known-issues.md`.
- Where two tables disagree, the table named as the source of truth in the column notes wins.

## accounts

One row per customer account (company). 818 accounts, including internal test accounts.

- `account_id`: primary key, `A` plus 5 digits.
- `company_name`: display name.
- `country`: two-letter code, one of US, DE, FR, GB, CA, JP.
- `segment`: `smb`, `mid` or `ent`.
- `billing_currency`: the currency the account is billed in. Source of truth for an account's currency.
- `billing_email`: the billing contact address.
- `signup_at`: when the account was created. An account can exist before it has a subscription, and some accounts never get one. The subscription start is recorded in `subscription_events`, not here.
- `is_test`: 1 for an internal test account, 0 otherwise. See `known-issues.md` for accounts that are test accounts although this flag is 0.

## users

One row per user seat inside an account.

- `user_id`: primary key, `USR-` plus 5 digits.
- `account_id`: foreign key to `accounts`.
- `email`, `role` (`owner`, `admin`, `member`).
- `created_at`: when the user was created.
- `deleted_at`: soft-delete marker. A deleted user is excluded from every user, usage and activation count, including events the user produced before the deletion.

## plans

Price list. One row per plan code. The list is complete: every `plan_code` appearing in `subscription_events` is here.

- `plan_code`: primary key. Format `<NAME>-M` (monthly) or `<NAME>-A` (annual). Names are STARTER, TEAM, GROWTH and SCALE.
- `billing_interval`: `monthly` or `annual`.
- `price_usd_cents`: price per billing interval in US cents. For an annual plan this is the price of the whole year.

## subscription_events

The event log of every subscription. One row per event, many rows per account. This table is the source of truth for whether an account is a paying customer and which plan it is on; `accounts` has no plan or status column.

- `event_id`: primary key.
- `account_id`: foreign key to `accounts`. An account has at most one subscription and at most one `start` event. Accounts that never started have no rows here.
- `event_ts`: when the event happened, UTC.
- `event_type`: `start` (subscription begins), `upgrade` (moves to a more expensive plan name), `downgrade` (moves to a cheaper plan name), `cancel` (subscription ends), `reactivate` (a cancelled subscription resumes). A plan change never changes the billing interval.
- `plan_code`: the plan in force after the event. For `cancel` it is the plan that was in force when the account cancelled.

## invoices

One row per invoice issued from 2026-04-01 00:00:00 UTC onward. Earlier invoices are not in the export.

- `invoice_id`: primary key.
- `account_id`: foreign key to `accounts`.
- `issued_at`: issue time, UTC.
- `invoice_type`: `subscription` (regular plan charge), `proration` (charge for an upgrade in the middle of a month) or `overage` (usage above plan limits).
- `currency`: currency code of the amounts on the invoice. Copied from the account when the invoice is issued; see `known-issues.md` for a period in which it was wrong. `accounts.billing_currency` is the source of truth.
- `subtotal_minor`: amount before discount and tax, minor units of the invoice's currency.
- `discount_minor`: discount, minor units, zero or positive.
- `tax_minor`: tax, minor units.
- `total_minor`: `subtotal_minor - discount_minor + tax_minor`.
- `status`: current status at export time: `paid`, `open` (issued, not yet paid, still collectable), `uncollectible` (written off as bad debt), `void` (cancelled, never valid), `draft` (not yet sent; the issue time is the planned send time).
- `loaded_batch`: `orig` for the first load of the row, `mig2` for a row that the billing migration loaded a second time. See `known-issues.md`.

## payments

One row per payment attempt against an invoice. An invoice can have several attempts (failed ones, then a succeeded one). `payments` is the source of truth for cash.

- `payment_id`: primary key.
- `invoice_id`: foreign key to `invoices`. The currency of a payment is the effective currency of its invoice (see `known-issues.md`).
- `attempt_no`: 1 for the first attempt on the invoice, 2 for the second, and so on.
- `attempted_at_local`: when the attempt was made, in the payment processor's local time, which is a fixed UTC-08:00 all year (no daylight saving). To get UTC add 8 hours. This is the only non-UTC timestamp in the export.
- `amount_minor`: amount of the attempt, minor units of the invoice's currency. It equals the invoice `total_minor`, tax included.
- `status`: `succeeded` or `failed`. Only a `succeeded` attempt moves money.
- `loaded_batch`: as in `invoices`.

## refunds

One row per refund. A payment can have more than one partial refund. Refunds are not duplicated by the migration.

- `refund_id`: primary key.
- `payment_id`: foreign key to `payments`, always a succeeded payment. Refunds have no currency column; the currency is that of the refunded payment's invoice.
- `refunded_at`: when the refund was issued, UTC. It can be in a different month or quarter than the payment or invoice.
- `amount_minor`: refunded amount in minor units of that currency.
- `reason`: free text category.

## support_tickets

One row per support ticket opened from 2026-04-01 00:00:00 UTC onward.

- `ticket_id`: primary key.
- `account_id`: foreign key to `accounts`.
- `opened_at`: UTC.
- `region`: `AMER`, `EMEA` or `APAC`.
- `priority`: `urgent`, `high`, `normal` or `low`.
- `channel`: `email`, `chat` or `web`.
- `first_response_at`: UTC time of the first reply by Brightloop; empty if the ticket has no reply yet.
- `closed_at`: UTC, empty if open.
- `deleted_at`: soft-delete marker (spam, mistaken tickets).

## usage_events

One row per product usage event. The table holds events from 2026-07-01 00:00:00 UTC to 2026-10-15 23:59:59 UTC and nothing earlier.

- `event_id`: primary key.
- `user_id`: foreign key to `users`.
- `account_id`: the user's account (always equal to `users.account_id`).
- `event_ts`: UTC.
- `event_type`: `login`, `report_run`, `export`, `api_call` or `heartbeat`. A `heartbeat` is an automatic background ping from the desktop client and is not something a person did.

## fx_rates

Daily exchange rates published on business days (Monday to Friday). There is no row for Saturdays, Sundays, or other days without a publication. USD has no rows because its rate is 1.

- `rate_date`: the date of publication (a calendar date, no time).
- `currency`: EUR, GBP, CAD or JPY.
- `usd_per_unit`: US dollars for one major unit of the currency (one euro, one pound, one Canadian dollar, one yen). Multiply a major-unit amount by this to get US dollars.
