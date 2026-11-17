"""Second, independent route to review.json: load the CSVs into SQLite and answer with SQL.

Usage: python3 alt_solver.py <fixture dir> <output dir>
"""
import csv
import json
import sqlite3
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
db = sqlite3.connect(":memory:")
for f in sorted(src.glob("*.csv")):
    with open(f, newline="") as fh:
        rd = csv.reader(fh)
        head = next(rd)
        db.execute("CREATE TABLE %s (%s)" % (f.stem, ",".join(head)))
        db.executemany("INSERT INTO %s VALUES (%s)" % (f.stem, ",".join("?" * len(head))), rd)

Q0, Q1 = "2026-07-01 00:00:00", "2026-10-01 00:00:00"


def q(sql, *a):
    return db.execute(sql, a).fetchall()


def two(x):
    return float(Decimal(repr(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if x is not None else 0.0


db.executescript("""
CREATE TABLE okacct AS SELECT account_id, billing_currency AS cur FROM accounts
  WHERE is_test <> '1' AND billing_email NOT LIKE '%@qa.brightloop.example';
CREATE TABLE inv AS
  SELECT DISTINCT i.invoice_id, i.account_id, i.issued_at, i.invoice_type, k.cur AS cur,
         CAST(i.subtotal_minor AS INTEGER) - CAST(i.discount_minor AS INTEGER) AS net_minor,
         CAST(i.tax_minor AS INTEGER) AS tax_minor, CAST(i.total_minor AS INTEGER) AS total_minor, i.status
  FROM invoices i JOIN okacct k ON k.account_id = i.account_id;
CREATE TABLE pay AS
  SELECT DISTINCT p.payment_id, p.invoice_id, p.status,
         datetime(p.attempted_at_local, '+8 hours') AS ts, CAST(p.amount_minor AS INTEGER) AS amount_minor
  FROM payments p;
""")


def conv(minor_expr, cur_expr, date_expr):
    return ("(%s) / CASE %s WHEN 'JPY' THEN 1.0 ELSE 100.0 END * COALESCE((SELECT usd_per_unit FROM fx_rates f "
            "WHERE f.currency = %s AND f.rate_date <= %s ORDER BY f.rate_date DESC LIMIT 1), 1.0)"
            % (minor_expr, cur_expr, cur_expr, date_expr))


BILLED = "status IN ('paid','open','uncollectible') AND issued_at >= ? AND issued_at < ?"
out = {}
rev = conv("net_minor", "cur", "date(issued_at)")
out["billed_revenue_usd"] = two(q("SELECT SUM(%s) FROM inv WHERE %s" % (rev, BILLED), Q0, Q1)[0][0])
out["billed_revenue_by_type"] = {t: two(q("SELECT SUM(%s) FROM inv WHERE invoice_type=? AND %s" % (rev, BILLED), t, Q0, Q1)[0][0])
                                 for t in ("subscription", "proration", "overage")}
out["billed_revenue_by_currency"] = {c: two(q("SELECT SUM(%s) FROM inv WHERE cur=? AND %s" % (rev, BILLED), c, Q0, Q1)[0][0])
                                     for c in ("USD", "EUR", "GBP", "CAD", "JPY")}
out["tax_billed_usd"] = two(q("SELECT SUM(%s) FROM inv WHERE %s" % (conv("tax_minor", "cur", "date(issued_at)"), BILLED), Q0, Q1)[0][0])
out["cash_collected_usd"] = two(q(
    "SELECT SUM(%s) FROM pay p JOIN inv i ON i.invoice_id = p.invoice_id WHERE p.status='succeeded' AND p.ts >= ? AND p.ts < ?"
    % conv("p.amount_minor", "i.cur", "date(p.ts)"), Q0, Q1)[0][0])
rrow = q("SELECT SUM(%s), COUNT(DISTINCT r.refund_id) FROM refunds r JOIN pay p ON p.payment_id = r.payment_id "
         "JOIN inv i ON i.invoice_id = p.invoice_id WHERE r.refunded_at >= ? AND r.refunded_at < ?"
         % conv("CAST(r.amount_minor AS INTEGER)", "i.cur", "date(r.refunded_at)"), Q0, Q1)[0]
out["refunds_usd"], out["refund_count"] = two(rrow[0]), rrow[1]
out["open_receivables_usd"] = two(q("SELECT SUM(%s) FROM inv WHERE status='open' AND issued_at < ?"
                                    % conv("total_minor", "cur", "'2026-09-30'"), Q1)[0][0])
rows = q("SELECT account_id, SUM(%s) FROM inv WHERE %s GROUP BY account_id" % (rev, BILLED), Q0, Q1)
rows = sorted(((two(v), a) for a, v in rows), key=lambda x: (-x[0], x[1]))[:5]
out["top_accounts_by_revenue"] = [{"account_id": a, "revenue_usd": v} for v, a in rows]

# customers: latest event strictly before T, per account, among non-test accounts
def state_view(name, T):
    db.execute("CREATE VIEW %s AS SELECT e.account_id, e.event_type, e.plan_code FROM subscription_events e "
               "JOIN okacct k ON k.account_id = e.account_id WHERE e.event_ts < '%s' AND e.event_ts = "
               "(SELECT MAX(x.event_ts) FROM subscription_events x WHERE x.account_id = e.account_id AND x.event_ts < '%s')"
               % (name, T, T))


state_view("s0", Q0)
state_view("s1", Q1)
db.executescript("""
CREATE VIEW m0 AS SELECT s.account_id, CASE p.billing_interval WHEN 'annual' THEN p.price_usd_cents/1200.0 ELSE p.price_usd_cents/100.0 END AS mrr
  FROM s0 s JOIN plans p ON p.plan_code = s.plan_code WHERE s.event_type <> 'cancel';
CREATE VIEW m1 AS SELECT s.account_id, s.plan_code, CASE p.billing_interval WHEN 'annual' THEN p.price_usd_cents/1200.0 ELSE p.price_usd_cents/100.0 END AS mrr
  FROM s1 s JOIN plans p ON p.plan_code = s.plan_code WHERE s.event_type <> 'cancel';
CREATE VIEW startq AS SELECT DISTINCT account_id FROM subscription_events WHERE event_type='start'
  AND event_ts >= '2026-07-01 00:00:00' AND event_ts < '2026-10-01 00:00:00';
""")
out["active_customers_start"] = q("SELECT COUNT(*) FROM m0")[0][0]
out["active_customers_end"] = q("SELECT COUNT(*) FROM m1")[0][0]
out["new_customers"] = q("SELECT COUNT(*) FROM startq s JOIN okacct k ON k.account_id = s.account_id")[0][0]
out["churned_customers"] = q("SELECT COUNT(*) FROM m0 WHERE account_id NOT IN (SELECT account_id FROM m1)")[0][0]
out["logo_churn_rate_pct"] = two(100.0 * out["churned_customers"] / out["active_customers_start"])
out["mrr_end_usd"] = two(q("SELECT SUM(mrr) FROM m1")[0][0])
b = {}
b["new"] = q("SELECT SUM(mrr) FROM m1 WHERE account_id NOT IN (SELECT account_id FROM m0) AND account_id IN (SELECT account_id FROM startq)")[0][0]
b["reactivation"] = q("SELECT SUM(mrr) FROM m1 WHERE account_id NOT IN (SELECT account_id FROM m0) AND account_id NOT IN (SELECT account_id FROM startq)")[0][0]
b["expansion"] = q("SELECT SUM(m1.mrr - m0.mrr) FROM m0 JOIN m1 USING (account_id) WHERE m1.mrr > m0.mrr")[0][0]
b["contraction"] = q("SELECT SUM(m1.mrr - m0.mrr) FROM m0 JOIN m1 USING (account_id) WHERE m1.mrr < m0.mrr")[0][0]
b["churn"] = -q("SELECT SUM(mrr) FROM m0 WHERE account_id NOT IN (SELECT account_id FROM m1)")[0][0]
out["mrr_bridge_usd"] = {k: two(v) for k, v in b.items()}
fam = {"starter": 0, "growth": 0, "scale": 0}
for name, n in q("SELECT CASE substr(plan_code,1,instr(plan_code,'-')-1) WHEN 'STARTER' THEN 'starter' WHEN 'SCALE' THEN 'scale' ELSE 'growth' END, COUNT(*) FROM m1 GROUP BY 1"):
    fam[name] = n
out["customers_by_plan_family_end"] = fam
out["upgrade_proration_usd"] = two(q("""
WITH ordered AS (
  SELECT e.account_id, e.event_ts, e.event_type, e.plan_code,
         LAG(e.plan_code) OVER (PARTITION BY e.account_id ORDER BY e.event_ts) AS prev_plan
  FROM subscription_events e JOIN okacct k ON k.account_id = e.account_id)
SELECT SUM((pn.price_usd_cents - po.price_usd_cents) / 100.0 *
  (julianday(date(o.event_ts,'start of month','+1 month')) - julianday(date(o.event_ts))) /
  (julianday(date(o.event_ts,'start of month','+1 month')) - julianday(date(o.event_ts,'start of month'))))
FROM ordered o JOIN plans pn ON pn.plan_code = o.plan_code JOIN plans po ON po.plan_code = o.prev_plan
WHERE o.event_type='upgrade' AND o.event_ts >= ? AND o.event_ts < ? AND pn.billing_interval='monthly'""", Q0, Q1)[0][0])

# support
T = q("SELECT t.priority, CAST(strftime('%s', t.first_response_at) AS INTEGER) - CAST(strftime('%s', t.opened_at) AS INTEGER), t.first_response_at "
      "FROM support_tickets t JOIN okacct k ON k.account_id = t.account_id WHERE t.deleted_at = '' AND t.opened_at >= ? AND t.opened_at < ?", Q0, Q1)
out["tickets_opened"] = len(T)
secs = sorted(s for p, s, fr in T if fr != "")
mid = len(secs) // 2
med = secs[mid] if len(secs) % 2 else (secs[mid - 1] + secs[mid]) / 2
out["median_first_response_hours"] = two(med / 3600.0)
lim = {"urgent": 3600, "high": 4 * 3600, "normal": 24 * 3600, "low": 72 * 3600}
out["sla_breach_pct"] = two(100.0 * sum(1 for p, s, fr in T if fr == "" or s > lim[p]) / len(T))

# usage
db.executescript("""
CREATE TABLE ev AS SELECT e.user_id, e.account_id, e.event_ts, e.event_type FROM usage_events e
  JOIN users u ON u.user_id = e.user_id AND u.deleted_at = '' JOIN okacct k ON k.account_id = u.account_id
  WHERE e.event_type <> 'heartbeat';
""")
out["monthly_active_users_sep"] = q("SELECT COUNT(DISTINCT user_id) FROM ev WHERE event_ts >= '2026-09-01 00:00:00' AND event_ts < ?", Q1)[0][0]
nu = q("SELECT COUNT(*), SUM(EXISTS(SELECT 1 FROM ev WHERE ev.user_id = u.user_id AND ev.event_ts >= u.created_at "
       "AND ev.event_ts < datetime(u.created_at, '+14 days'))) FROM users u JOIN okacct k ON k.account_id = u.account_id "
       "WHERE u.deleted_at = '' AND u.created_at >= ? AND u.created_at < ?", Q0, Q1)[0]
out["activation_rate_pct"] = two(100.0 * nu[1] / nu[0])
out["events_by_type"] = {t: q("SELECT COUNT(*) FROM ev WHERE event_type=? AND event_ts >= ? AND event_ts < ?", t, Q0, Q1)[0][0]
                         for t in ("login", "report_run", "export", "api_call")}
out["top_accounts_by_usage"] = [{"account_id": a, "events": n} for a, n in q(
    "SELECT account_id, COUNT(*) AS n FROM ev WHERE event_ts >= ? AND event_ts < ? GROUP BY account_id ORDER BY n DESC, account_id ASC LIMIT 5", Q0, Q1)]
(dst / "review.json").write_text(json.dumps(out, indent=1) + "\n")
