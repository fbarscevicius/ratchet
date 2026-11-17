"""Check review.json against the expected quarterly review values."""
import json
import sys
from pathlib import Path

# BEGIN EXPECTED
EXPECTED = {
 "billed_revenue_usd": 325112.87,
 "billed_revenue_by_type": {
  "subscription": 158015.12,
  "proration": 2188.07,
  "overage": 164909.68
 },
 "billed_revenue_by_currency": {
  "USD": 196590.23,
  "EUR": 47110.46,
  "GBP": 19771.63,
  "CAD": 49523.48,
  "JPY": 12117.07
 },
 "tax_billed_usd": 16728.63,
 "cash_collected_usd": 305385.13,
 "refunds_usd": 6317.01,
 "refund_count": 123,
 "open_receivables_usd": 28543.4,
 "top_accounts_by_revenue": [
  {
   "account_id": "A00800",
   "revenue_usd": 38000.0
  },
  {
   "account_id": "A00801",
   "revenue_usd": 30494.31
  },
  {
   "account_id": "A00803",
   "revenue_usd": 24500.0
  },
  {
   "account_id": "A00802",
   "revenue_usd": 19947.58
  },
  {
   "account_id": "A00804",
   "revenue_usd": 15250.0
  }
 ],
 "active_customers_start": 560,
 "active_customers_end": 639,
 "new_customers": 125,
 "churned_customers": 40,
 "logo_churn_rate_pct": 7.14,
 "mrr_end_usd": 50952.17,
 "mrr_bridge_usd": {
  "new": 8949.67,
  "reactivation": 352.83,
  "expansion": 3108.33,
  "contraction": -2485.0,
  "churn": -3000.0
 },
 "customers_by_plan_family_end": {
  "starter": 217,
  "growth": 301,
  "scale": 121
 },
 "upgrade_proration_usd": 2233.26,
 "tickets_opened": 734,
 "median_first_response_hours": 9.25,
 "sla_breach_pct": 22.48,
 "monthly_active_users_sep": 893,
 "activation_rate_pct": 43.77,
 "events_by_type": {
  "login": 1907,
  "report_run": 1106,
  "export": 441,
  "api_call": 606
 },
 "top_accounts_by_usage": [
  {
   "account_id": "A00810",
   "events": 150
  },
  {
   "account_id": "A00811",
   "events": 130
  },
  {
   "account_id": "A00812",
   "events": 110
  },
  {
   "account_id": "A00813",
   "events": 100
  },
  {
   "account_id": "A00814",
   "events": 80
  }
 ]
}
# END EXPECTED
TOL = 0.02
COUNTS = {"refund_count", "active_customers_start", "active_customers_end", "new_customers",
          "churned_customers", "tickets_opened", "monthly_active_users_sep"}
BREAKDOWNS = {"billed_revenue_by_type", "billed_revenue_by_currency", "mrr_bridge_usd",
              "customers_by_plan_family_end", "events_by_type"}
LISTS = {"top_accounts_by_revenue": ("account_id", "revenue_usd"), "top_accounts_by_usage": ("account_id", "events")}
INT_BREAKDOWNS = {"customers_by_plan_family_end", "events_by_type"}


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) != float("inf")


def close(got, want, exact):
    if not num(got):
        return False
    if exact:
        return got == want and float(got).is_integer()
    return abs(got - want) <= TOL


def judge(name, got, want):
    """Return None when the metric is right, else a short reason."""
    if name in BREAKDOWNS:
        if not isinstance(got, dict):
            return "not an object"
        if set(got) != set(want):
            return "keys differ"
        for k in want:
            if not close(got[k], want[k], name in INT_BREAKDOWNS):
                return "value wrong for key " + k
        return None
    if name in LISTS:
        if not isinstance(got, list) or len(got) != len(want):
            return "not a list of the right length"
        idk, valk = LISTS[name]
        for pos, (g, w) in enumerate(zip(got, want)):
            if not isinstance(g, dict) or set(g) != {idk, valk}:
                return "entry %d has wrong keys" % (pos + 1)
            if g[idk] != w[idk]:
                return "entry %d is the wrong account (order or membership)" % (pos + 1)
            if not close(g[valk], w[valk], name == "top_accounts_by_usage"):
                return "entry %d has the wrong value" % (pos + 1)
        return None
    if not close(got, want, name in COUNTS):
        return "value wrong"
    return None


def main():
    total = len(EXPECTED)
    try:
        got = json.loads((Path(sys.argv[1]) / "review.json").read_text())
    except FileNotFoundError:
        print("FAIL review.json is missing")
        print("SCORE 0/%d" % total)
        return 1
    except Exception:
        print("FAIL review.json is not valid JSON")
        print("SCORE 0/%d" % total)
        return 1
    if not isinstance(got, dict):
        print("FAIL review.json is not a JSON object")
        print("SCORE 0/%d" % total)
        return 1
    passed = 0
    for name, want in EXPECTED.items():
        try:
            if name not in got:
                why = "key missing"
            else:
                why = judge(name, got[name], want)
        except Exception:
            why = "malformed value"
        if why is None:
            passed += 1
        else:
            print("FAIL %s: %s" % (name, why))
    print("SCORE %d/%d" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        print("FAIL check could not run on this output")
        print("SCORE 0/%d" % len(EXPECTED))
        sys.exit(1)
