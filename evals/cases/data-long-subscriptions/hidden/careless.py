"""Run the reference solver with one rule switched off at a time and report which checkpoints the check rejects.

Also runs the per-checkpoint mutation proof: the careless value replaces the solution value in a copy of
review.json and the real check must report exactly that checkpoint as failed.
"""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CASE = Path(__file__).resolve().parent.parent


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


solve = load(CASE / "hidden/solution/solve.py", "solve")
check = load(CASE / "hidden/check.py", "check")
EXP = check.EXPECTED

MISTAKES = {
    "nodedup": "keeps both copies of the migration rows",
    "keep_test": "keeps test accounts",
    "flag_only_test": "uses only is_test, misses the QA-domain accounts",
    "keep_void_draft": "includes void and draft invoices",
    "no_cad_fix": "trusts invoices.currency (CAD invoices read as USD before 2026-07-15)",
    "fx_exact": "needs an exact-date rate, drops weekend dates",
    "fx_qend": "converts everything at the quarter-end rate",
    "fx_per100_jpy": "applies the resolved JPY per-100 note",
    "jpy_exp2": "treats JPY as two-decimal minor units",
    "fanout_rev": "sums invoice amounts over a join to payment attempts",
    "pay_local_as_utc": "reads payment local time as UTC",
    "refund_by_payment_period": "dates a refund by its payment",
    "open_issue_rate": "converts open invoices at the issue-date rate",
    "open_q_only": "counts only open invoices issued in the quarter",
    "tax_in_revenue": "includes tax in revenue",
    "tie_desc": "breaks ties by account_id descending",
    "cust_all_accounts": "counts accounts as customers (no subscription events needed)",
    "ever_started": "customer = ever started, cancels ignored",
    "new_by_signup": "new customers by accounts.signup_at",
    "churn_cancel_events": "churn = cancel events in the quarter",
    "date_inclusive": "treats events at the boundary instant as before it",
    "annual_full_mrr": "annual plans at full price in MRR",
    "react_as_new": "reactivation counted as new",
    "no_family_merge": "keeps TEAM and GROWTH as separate plans",
    "proration_30": "30-day month for proration",
    "proration_excl_day": "proration excludes the event day",
    "proration_all": "prorates annual upgrades too",
    "tickets_keep_deleted": "keeps soft-deleted tickets",
    "emea_shift": "applies the resolved EMEA time fix",
    "median_mean": "mean instead of median",
    "unanswered_ok": "unanswered tickets not breaches and not in denominator",
    "breach_ge": "a reply at exactly the target is a breach",
    "keep_deleted_users": "keeps soft-deleted users and their events",
    "count_heartbeat": "counts heartbeat events as activity",
    "activation_cut_q": "cuts the 14-day window at quarter end",
    "activation_active_only": "denominator only users with events",
}


def rejected(got):
    """Names of checkpoints the check rejects for a full output dict."""
    bad = []
    for k, want in EXP.items():
        if k not in got or check.judge(k, got[k], want) is not None:
            bad.append(k)
    return bad


def main():
    table = {}
    for m in MISTAKES:
        out = solve.compute(CASE / "fixture", {m})
        table[m] = (rejected(out), out)
    covered = {}
    for m, (bad, out) in table.items():
        print("| %s | %s | %s |" % (m, MISTAKES[m], ", ".join(bad) or "none"))
        for k in bad:
            covered.setdefault(k, []).append(m)
    print()
    missing = [k for k in EXP if k not in covered]
    print("checkpoints with no rejected careless value:", missing or "none")
    # mutation proof
    sol = json.loads((CASE / "hidden/solution/review.json").read_text())
    ok_all = True
    print()
    for k in EXP:
        m = covered[k][0]
        mutated = dict(sol)
        mutated[k] = table[m][1][k]
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "review.json").write_text(json.dumps(mutated))
            r = subprocess.run([sys.executable, "-I", str(CASE / "hidden/check.py"), t], capture_output=True, text=True)
        lines = r.stdout.strip().splitlines()
        fails = [l.split(":")[0] for l in lines if l.startswith("FAIL")]
        good = fails == ["FAIL " + k] and lines[-1] == "SCORE %d/%d" % (len(EXP) - 1, len(EXP))
        ok_all &= good
        print("| %s | %s | %s | %s |" % (k, m, lines[-1], "ok" if good else "UNEXPECTED " + str(fails)))
    print("mutation proof:", "all pass" if ok_all else "FAILED")


if __name__ == "__main__":
    main()
