"""Derive review.json from the CSV exports and the three documents in the directory given (default: current)."""
import bisect
import csv
import json
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

FMT = "%Y-%m-%d %H:%M:%S"
Q0, Q1 = datetime(2026, 7, 1), datetime(2026, 10, 1)
EXP = {"USD": 2, "EUR": 2, "GBP": 2, "CAD": 2, "JPY": 0}
SLA = {"urgent": 1, "high": 4, "normal": 24, "low": 72}
COUNTED = ("login", "report_run", "export", "api_call")


def ts(s):
    return datetime.strptime(s, FMT) if s else None


def rows(d, name):
    with open(Path(d) / f"{name}.csv", newline="") as f:
        return list(csv.DictReader(f))


def r2(x):
    return float(Fraction((Fraction(x) * 200 + 1) // 2, 100))


def in_q(t):
    return Q0 <= t < Q1


def compute(d, flags=()):
    F = set(flags)
    accounts = {r["account_id"]: r for r in rows(d, "accounts")}
    qa = "@qa.brightloop.example"
    if "keep_test" in F:
        test = set()
    elif "flag_only_test" in F:
        test = {k for k, r in accounts.items() if r["is_test"] == "1"}
    else:
        test = {k for k, r in accounts.items() if r["is_test"] == "1" or r["billing_email"].endswith(qa)}
    ok = lambda aid: aid not in test

    # fx
    fx = defaultdict(lambda: ([], []))
    for r in rows(d, "fx_rates"):
        v = Fraction(Decimal(r["usd_per_unit"]))
        dt = date.fromisoformat(r["rate_date"])
        if "fx_per100_jpy" in F and r["currency"] == "JPY" and dt < date(2026, 7, 9):
            v /= 100
        fx[r["currency"]][0].append(dt)
        fx[r["currency"]][1].append(v)

    def rate(cur, when):
        if cur == "USD":
            return Fraction(1)
        if "fx_qend" in F:
            when = date(2026, 9, 30)
        ds, vs = fx[cur]
        day = when.date() if isinstance(when, datetime) else when
        i = bisect.bisect_right(ds, day) - 1
        if "fx_exact" in F:
            return vs[i] if ds[i] == day else Fraction(0)
        return vs[i]

    def exp(cur):
        return 2 if (cur == "JPY" and "jpy_exp2" in F) else EXP[cur]

    def usd(minor, cur, when):
        return Fraction(int(minor), 10 ** exp(cur)) * rate(cur, when)

    # invoices and payments, dedup
    invs = {}
    for r in rows(d, "invoices"):
        if "nodedup" in F:
            invs[(r["invoice_id"], r["loaded_batch"])] = r
        else:
            invs.setdefault(r["invoice_id"], r)
    inv_list = list(invs.values())
    for r in inv_list:
        r["_ts"] = ts(r["issued_at"])
        r["_cur"] = r["currency"] if "no_cad_fix" in F else accounts[r["account_id"]]["billing_currency"]
    inv_by_id = {r["invoice_id"]: r for r in inv_list}
    pay_rows = rows(d, "payments")
    pays = {}
    for r in pay_rows:
        if "nodedup" in F:
            pays[(r["payment_id"], r["loaded_batch"])] = r
        else:
            pays.setdefault(r["payment_id"], r)
    pay_list = list(pays.values())
    for p in pay_list:
        shift = timedelta(0) if "pay_local_as_utc" in F else timedelta(hours=8)
        p["_ts"] = ts(p["attempted_at_local"]) + shift

    out = {}
    if "keep_void_draft" in F:
        billed_status = ("paid", "open", "uncollectible", "void", "draft")
    else:
        billed_status = ("paid", "open", "uncollectible")
    bill = [i for i in inv_list if ok(i["account_id"]) and i["status"] in billed_status and in_q(i["_ts"])]

    def net(i):
        m = int(i["subtotal_minor"]) - int(i["discount_minor"])
        if "tax_in_revenue" in F:
            m += int(i["tax_minor"])
        return usd(m, i["_cur"], i["_ts"])

    if "fanout_rev" in F:
        cnt = defaultdict(int)
        for p in pay_list:
            cnt[p["invoice_id"]] += 1
        weight = lambda i: max(cnt.get(i["invoice_id"], 0), 1)
    else:
        weight = lambda i: 1
    out["billed_revenue_usd"] = r2(sum(net(i) * weight(i) for i in bill))
    out["billed_revenue_by_type"] = {t: r2(sum((net(i) * weight(i) for i in bill if i["invoice_type"] == t), Fraction(0)))
                                     for t in ("subscription", "proration", "overage")}
    out["billed_revenue_by_currency"] = {c: r2(sum((net(i) * weight(i) for i in bill if i["_cur"] == c), Fraction(0)))
                                         for c in ("USD", "EUR", "GBP", "CAD", "JPY")}
    out["tax_billed_usd"] = r2(sum(usd(i["tax_minor"], i["_cur"], i["_ts"]) * weight(i) for i in bill))
    cash = [p for p in pay_list if p["status"] == "succeeded" and in_q(p["_ts"])
            and ok(inv_by_id[p["invoice_id"]]["account_id"])]
    out["cash_collected_usd"] = r2(sum(usd(p["amount_minor"], inv_by_id[p["invoice_id"]]["_cur"], p["_ts"]) for p in cash))

    pay_by_id = defaultdict(list)
    for p in pay_list:
        pay_by_id[p["payment_id"]].append(p)
    rf, rf_usd = 0, Fraction(0)
    for r in rows(d, "refunds"):
        t = ts(r["refunded_at"])
        for p in pay_by_id[r["payment_id"]]:        # one row per payment unless duplicates were kept
            inv = inv_by_id.get(p["invoice_id"]) or invs[(p["invoice_id"], p["loaded_batch"])]
            if not ok(inv["account_id"]):
                continue
            when = p["_ts"] if "refund_by_payment_period" in F else t
            if in_q(when):
                rf += 1
                rf_usd += usd(r["amount_minor"], inv["_cur"], t)
    out["refunds_usd"] = r2(rf_usd)
    out["refund_count"] = rf

    op = [i for i in inv_list if ok(i["account_id"]) and i["status"] == "open" and i["_ts"] < Q1
          and (not ("open_q_only" in F) or in_q(i["_ts"]))]
    if "open_issue_rate" in F:
        out["open_receivables_usd"] = r2(sum(usd(i["total_minor"], i["_cur"], i["_ts"]) for i in op))
    else:
        out["open_receivables_usd"] = r2(sum(usd(i["total_minor"], i["_cur"], date(2026, 9, 30)) for i in op))
    per = defaultdict(Fraction)
    for i in bill:
        per[i["account_id"]] += net(i) * weight(i)
    ranked = sorted(((int((v * 200 + 1) // 2), k) for k, v in per.items()),
                    key=(lambda x: (-x[0], x[1])) if "tie_desc" not in F else (lambda x: (-x[0], [-ord(c) for c in x[1]])))
    out["top_accounts_by_revenue"] = [{"account_id": k, "revenue_usd": c / 100} for c, k in ranked[:5]]

    # subscriptions
    plans = {r["plan_code"]: (r["billing_interval"], int(r["price_usd_cents"])) for r in rows(d, "plans")}
    ev = defaultdict(list)
    for r in rows(d, "subscription_events"):
        ev[r["account_id"]].append((ts(r["event_ts"]), r["event_id"], r["event_type"], r["plan_code"]))
    for v in ev.values():
        v.sort()
    cust = {a: v for a, v in ev.items() if ok(a)}
    if "cust_all_accounts" in F:
        cust = {a: ev.get(a, []) for a in accounts if ok(a)}

    def state(a, T):
        last = None
        for e in cust[a]:
            if e[0] < T or ("date_inclusive" in F and e[0] <= T):
                last = e
        return last

    def paying(a, T):
        e = state(a, T)
        if "cust_all_accounts" in F:
            return ts(accounts[a]["signup_at"]) < T and (e is None or e[2] != "cancel")
        return e is not None and e[2] != "cancel"

    if "ever_started" in F:
        paying = lambda a, T: any(e[0] < T and e[2] == "start" for e in cust[a])

    def monthly(code_):
        iv, cents = plans[code_]
        v = Fraction(cents, 100)
        return v if (iv == "monthly" or "annual_full_mrr" in F) else v / 12

    def mrr(a, T):
        e = state(a, T)
        return monthly(e[3]) if paying(a, T) and e else Fraction(0)

    a0 = [a for a in cust if paying(a, Q0)]
    a1 = [a for a in cust if paying(a, Q1)]
    out["active_customers_start"] = len(a0)
    out["active_customers_end"] = len(a1)
    if "new_by_signup" in F:
        out["new_customers"] = sum(1 for a in cust if in_q(ts(accounts[a]["signup_at"])))
    else:
        out["new_customers"] = sum(1 for a in cust if any(e[2] == "start" and in_q(e[0]) for e in cust[a]))
    if "churn_cancel_events" in F:
        out["churned_customers"] = sum(1 for a in cust for e in cust[a] if e[2] == "cancel" and in_q(e[0]))
    else:
        out["churned_customers"] = sum(1 for a in a0 if not paying(a, Q1))
    out["logo_churn_rate_pct"] = r2(Fraction(out["churned_customers"], out["active_customers_start"]) * 100)
    out["mrr_end_usd"] = r2(sum(mrr(a, Q1) for a in cust))
    br = {k: Fraction(0) for k in ("new", "reactivation", "expansion", "contraction", "churn")}
    for a in cust:
        s, e = mrr(a, Q0), mrr(a, Q1)
        started_in_q = any(x[2] == "start" and in_q(x[0]) for x in cust[a])
        if s == 0 and e > 0:
            br["new" if (started_in_q or "react_as_new" in F) else "reactivation"] += e
        elif s > 0 and e == 0:
            br["churn"] -= s
        elif s > 0 and e > s:
            br["expansion"] += e - s
        elif s > 0 and e < s:
            br["contraction"] += e - s
    out["mrr_bridge_usd"] = {k: r2(v) for k, v in br.items()}
    fam = {"starter": 0, "growth": 0, "scale": 0}
    if "no_family_merge" in F:
        fam = {"starter": 0, "team": 0, "growth": 0, "scale": 0}
    for a in a1:
        if state(a, Q1) is None:
            continue
        n = state(a, Q1)[3].split("-")[0]
        key = {"STARTER": "starter", "TEAM": "growth", "GROWTH": "growth", "SCALE": "scale"}[n]
        if "no_family_merge" in F and n == "TEAM":
            key = "team"
        fam[key] += 1
    out["customers_by_plan_family_end"] = fam
    pro = Fraction(0)
    for a, v in cust.items():
        for idx, e in enumerate(v):
            if e[2] != "upgrade" or not in_q(e[0]):
                continue
            if not e[3].endswith("-M") and "proration_all" not in F:
                continue
            diff = Fraction(plans[e[3]][1] - plans[v[idx - 1][3]][1], 100)
            dd = e[0].date()
            nxt = date(dd.year + (dd.month == 12), dd.month % 12 + 1, 1)
            n = (nxt - date(dd.year, dd.month, 1)).days
            k = (nxt - dd).days
            if "proration_30" in F:
                n, k = 30, 30 - dd.day + 1
            if "proration_excl_day" in F:
                k -= 1
            pro += diff * k / n
    out["upgrade_proration_usd"] = r2(pro)

    # support
    tk = []
    for r in rows(d, "support_tickets"):
        if not ok(r["account_id"]):
            continue
        if r["deleted_at"] and "tickets_keep_deleted" not in F:
            continue
        o = ts(r["opened_at"])
        if in_q(o):
            fr = ts(r["first_response_at"])
            if fr and "emea_shift" in F and r["region"] == "EMEA":
                fr -= timedelta(hours=2)
            tk.append((o, fr, r["priority"]))
    out["tickets_opened"] = len(tk)
    hrs = sorted(Fraction(int((f - o).total_seconds()), 3600) for o, f, _ in tk if f)
    m = len(hrs)
    if "median_mean" in F:
        out["median_first_response_hours"] = r2(sum(hrs) / m)
    else:
        out["median_first_response_hours"] = r2(hrs[m // 2] if m % 2 else (hrs[m // 2 - 1] + hrs[m // 2]) / 2)
    nb, den = 0, 0
    for o, f, p in tk:
        lim = SLA[p] * 3600
        if f is None:
            if "unanswered_ok" in F:
                continue
            nb += 1
        else:
            el = (f - o).total_seconds()
            nb += (el >= lim) if "breach_ge" in F else (el > lim)
        den += 1
    out["sla_breach_pct"] = r2(Fraction(nb, den if "unanswered_ok" in F else len(tk)) * 100)

    # usage
    users = {r["user_id"]: r for r in rows(d, "users")}

    def good_user(u):
        r = users[u]
        return ok(r["account_id"]) and (not r["deleted_at"] or "keep_deleted_users" in F)

    evs = []
    for r in rows(d, "usage_events"):
        if r["event_type"] in COUNTED or ("count_heartbeat" in F and r["event_type"] == "heartbeat"):
            if good_user(r["user_id"]):
                evs.append((r["user_id"], r["account_id"], ts(r["event_ts"]), r["event_type"]))
    sep0 = datetime(2026, 9, 1)
    out["monthly_active_users_sep"] = len({u for u, a, t, y in evs if sep0 <= t < Q1})
    byu = defaultdict(list)
    for u, a, t, y in evs:
        byu[u].append(t)
    newu = [u for u, r in users.items() if in_q(ts(r["created_at"])) and good_user(u)]
    n_act = 0
    for u in newu:
        c = ts(users[u]["created_at"])
        end = c + timedelta(days=14)
        if "activation_cut_q" in F:
            end = min(end, Q1)
        n_act += any(c <= t < end for t in byu.get(u, []))
    den = len([u for u in newu if byu.get(u)]) if "activation_active_only" in F else len(newu)
    out["activation_rate_pct"] = r2(Fraction(n_act, den) * 100)
    out["events_by_type"] = {t: sum(1 for u, a, x, y in evs if y == t and in_q(x)) for t in COUNTED}
    cnt = defaultdict(int)
    for u, a, t, y in evs:
        if in_q(t):
            cnt[a] += 1
    order = (lambda x: (-x[1], x[0])) if "tie_desc" not in F else (lambda x: (-x[1], [-ord(c) for c in x[0]]))
    out["top_accounts_by_usage"] = [{"account_id": k, "events": v} for k, v in sorted(cnt.items(), key=order)[:5]]
    return out


if __name__ == "__main__":
    d = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    (d / "review.json").write_text(json.dumps(compute(d), indent=1) + "\n")
