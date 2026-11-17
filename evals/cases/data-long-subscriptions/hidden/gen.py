#!/usr/bin/env python3
"""Seeded generator for the Brightloop Q3 2026 review fixture.

Writes fixture/*.csv, hidden/expected.json, and rewrites the EXPECTED block in
hidden/check.py. Expected values are computed here from the true (pre-corruption)
entities, independently of hidden/solution/solve.py.
"""
import bisect
import csv
import json
import random
import re
from datetime import datetime, timedelta, date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

CASE = Path(__file__).resolve().parent.parent
FIX = CASE / "fixture"
R = random.Random(20261017)

FMT = "%Y-%m-%d %H:%M:%S"
Q0 = datetime(2026, 7, 1)
Q1 = datetime(2026, 10, 1)
HORIZON = datetime(2026, 10, 16)
TBL0 = datetime(2026, 4, 1)          # invoices/payments/refunds/tickets start here
RENAME = datetime(2026, 8, 15)
MIG0, MIG1 = datetime(2026, 8, 11), datetime(2026, 8, 14)
CADFIX = datetime(2026, 7, 15)
QA = "qa.brightloop.example"


def D(y, m, d, h=0, mi=0, s=0):
    return datetime(y, m, d, h, mi, s)


def fmt(t):
    return t.strftime(FMT) if t else ""


def rhu(x):
    return int((Fraction(x) * 2 + 1) // 2)


def r2(x):
    return float(Fraction(rhu(Fraction(x) * 100), 100))


def rt(dt):
    return dt - timedelta(microseconds=dt.microsecond)


def rand_ts(a, b):
    span = int((b - a).total_seconds())
    return a + timedelta(seconds=R.randrange(max(span, 1)))


EXP = {"USD": 2, "EUR": 2, "GBP": 2, "CAD": 2, "JPY": 0}
CUR = {"US": "USD", "DE": "EUR", "FR": "EUR", "GB": "GBP", "CA": "CAD", "JP": "JPY"}
TAX = {"US": Fraction(0), "DE": Fraction(19, 100), "FR": Fraction(20, 100),
       "GB": Fraction(20, 100), "CA": Fraction(5, 100), "JP": Fraction(10, 100)}
REGION = {"US": "AMER", "CA": "AMER", "DE": "EMEA", "FR": "EMEA", "GB": "EMEA", "JP": "APAC"}
PLANS = {
    "STARTER-M": ("monthly", 2900), "STARTER-A": ("annual", 29000),
    "TEAM-M": ("monthly", 7900), "TEAM-A": ("annual", 79000),
    "GROWTH-M": ("monthly", 7900), "GROWTH-A": ("annual", 79000),
    "SCALE-M": ("monthly", 19900), "SCALE-A": ("annual", 199000),
}
FAMILY = {"STARTER": "starter", "TEAM": "growth", "GROWTH": "growth", "SCALE": "scale"}
RANK = {"starter": 0, "growth": 1, "scale": 2}


def fam_of(code):
    return FAMILY[code.split("-")[0]]


def code(fam, interval, ts):
    name = {"starter": "STARTER", "scale": "SCALE"}.get(fam) or ("GROWTH" if ts >= RENAME else "TEAM")
    return name + ("-M" if interval == "monthly" else "-A")


def monthly_usd(c):
    iv, cents = PLANS[c]
    return Fraction(cents, 100) / (12 if iv == "annual" else 1)


# ---------------------------------------------------------------- fx
fx_dates, fx_rows = {}, []
d = date(2026, 3, 23)
walk = {"EUR": 1.08, "GBP": 1.27, "CAD": 0.73, "JPY": 0.0066}
fxr = {c: ([], []) for c in walk}
while d < date(2026, 10, 17):
    if d.weekday() < 5:
        for c in walk:
            walk[c] *= 1 + R.gauss(0, 0.003)
            s = ("%.8f" if c == "JPY" else "%.6f") % walk[c]
            fx_rows.append((d.isoformat(), c, s))
            fxr[c][0].append(d)
            fxr[c][1].append(Fraction(Decimal(s)))
    d += timedelta(days=1)


def rate(cur, dt):
    if cur == "USD":
        return Fraction(1)
    ds, vs = fxr[cur]
    day = dt.date() if isinstance(dt, datetime) else dt
    return vs[bisect.bisect_right(ds, day) - 1]


# ---------------------------------------------------------------- accounts
accounts, A = [], {}
WORDS1 = "Alder Birch Cedar Dune Ember Fjord Glade Harbor Iris Juniper Kestrel Lumen Maple Nimbus Orchid Pine Quartz Ridge Sable Tidal Umber Vale Willow Yarrow Zephyr".split()
WORDS2 = "Freight Labs Foods Works Systems Media Health Logistics Energy Studio Capital Retail Robotics Analytics Supply Travel".split()


def add_account(signup, country, segment, test=0, qa=False, events=None, plain=False, name=None):
    i = len(accounts) + 1
    nm = name or f"{R.choice(WORDS1)} {R.choice(WORDS2)} {i}"
    slug = re.sub(r"[^a-z0-9]", "", nm.lower())
    a = dict(id=f"A{i:05d}", name=nm, country=country, segment=segment, cur=CUR[country],
             email=f"billing@{QA if qa else slug + '.example'}", signup=signup, test=test,
             events=events if events is not None else [], plain=plain, users=[], managed=False)
    accounts.append(a)
    A[a["id"]] = a
    return a


def step_fam(f):
    if f == "starter":
        return "growth"
    if f == "scale":
        return "growth"
    return "scale" if R.random() < 0.5 else "starter"


def gen_events(a, start):
    seg = a["segment"]
    w = {"smb": (60, 35, 5), "mid": (10, 55, 35), "ent": (0, 20, 80)}[seg]
    fam = R.choices(["starter", "growth", "scale"], w)[0]
    iv = "annual" if R.random() < 0.30 else "monthly"
    ev = [("start", start, code(fam, iv, start))]
    lo, hi = start + timedelta(days=1), HORIZON - timedelta(days=1)
    if hi <= lo:
        return ev
    k = R.choices([0, 1, 2], [60, 30, 10])[0]
    cancel = R.random() < 0.22
    times = sorted(rand_ts(lo, hi) for _ in range(k + (1 if cancel else 0)))
    for idx, t in enumerate(times):
        if cancel and idx == len(times) - 1:
            ev.append(("cancel", t, code(fam, iv, t)))
            if R.random() < 0.30:
                r = t + timedelta(days=1) + timedelta(seconds=R.randrange(60 * 86400))
                if r < HORIZON:
                    f2 = fam if R.random() < 0.7 else step_fam(fam)
                    ev.append(("reactivate", r, code(f2, iv, r)))
        else:
            nf = step_fam(fam)
            typ = "upgrade" if RANK[nf] > RANK[fam] else "downgrade"
            fam = nf
            ev.append((typ, t, code(fam, iv, t)))
    return ev


N_REG = 780
for i in range(N_REG):
    off = int(725 * (R.random() ** 0.7))
    signup = D(2024, 10, 1) + timedelta(days=off, seconds=R.randrange(86400))
    country = R.choices(list(CUR), [50, 8, 6, 12, 12, 6])[0]
    seg = R.choices(["smb", "mid", "ent"], [70, 22, 8])[0]
    a = add_account(signup, country, seg, test=1 if i % 28 == 5 else 0, qa=(i % 55 == 11))
    if R.random() < 0.05:
        a["events"] = []
    else:
        start = signup + timedelta(seconds=R.randrange(10 * 86400)) if R.random() < 0.4 else signup
        if start >= HORIZON - timedelta(days=1):
            start = signup
        a["events"] = gen_events(a, start)

# ---------------------------------------------------------------- planted subscription accounts
def planted(country, seg, evs, signup=None, **kw):
    a = add_account(signup or evs[0][1], country, seg, events=evs, **kw)
    a["managed"] = True
    return a


E = {}
E["c0630"] = planted("US", "smb", [("start", D(2025, 11, 2, 10), "STARTER-M"), ("cancel", D(2026, 6, 30, 23, 40), "STARTER-M")])
E["c0701"] = planted("DE", "smb", [("start", D(2025, 12, 5, 9), "STARTER-M"), ("cancel", D(2026, 7, 1, 0, 0, 0), "STARTER-M")])
E["c0930"] = planted("GB", "mid", [("start", D(2025, 10, 10, 8), "TEAM-M"), ("cancel", D(2026, 9, 30, 23, 50), "TEAM-M")])
E["c1001"] = planted("US", "mid", [("start", D(2025, 10, 12, 8), "TEAM-A"), ("cancel", D(2026, 10, 1, 0, 0, 0), "TEAM-A")])
E["s0701"] = planted("CA", "smb", [("start", D(2026, 7, 1, 0, 0, 0), "STARTER-M")], signup=D(2026, 6, 29, 15))
E["s1001"] = planted("US", "smb", [("start", D(2026, 10, 1, 0, 0, 0), "STARTER-M")], signup=D(2026, 9, 28, 12))
E["u0930"] = planted("US", "smb", [("start", D(2026, 2, 3, 9), "STARTER-M"), ("upgrade", D(2026, 9, 30, 23, 59), "GROWTH-M")])
E["u1001"] = planted("US", "smb", [("start", D(2026, 2, 4, 9), "STARTER-M"), ("upgrade", D(2026, 10, 1, 0, 0, 0), "GROWTH-M")])
E["u0701"] = planted("FR", "mid", [("start", D(2026, 3, 7, 9), "TEAM-M"), ("upgrade", D(2026, 7, 1, 0, 0, 10), "SCALE-M")])
E["cr_same"] = planted("US", "mid", [("start", D(2025, 9, 15, 9), "TEAM-M"), ("cancel", D(2026, 8, 1, 12), "TEAM-M"), ("reactivate", D(2026, 8, 15, 12), "GROWTH-M")])
E["react_old"] = planted("US", "smb", [("start", D(2025, 6, 10, 9), "STARTER-A"), ("cancel", D(2026, 3, 2, 9), "STARTER-A"), ("reactivate", D(2026, 8, 20, 9), "STARTER-M")])
E["new_cr"] = planted("GB", "mid", [("start", D(2026, 7, 10, 9), "TEAM-M"), ("cancel", D(2026, 8, 5, 9), "TEAM-M"), ("reactivate", D(2026, 8, 25, 9), "SCALE-M")])
E["exp_cr"] = planted("US", "smb", [("start", D(2025, 8, 1, 9), "STARTER-M"), ("cancel", D(2026, 7, 20, 9), "STARTER-M"), ("reactivate", D(2026, 7, 30, 9), "GROWTH-M")])
E["c_late"] = planted("DE", "mid", [("start", D(2025, 12, 1, 9), "TEAM-M"), ("cancel", D(2026, 9, 20, 9), "GROWTH-M"), ("reactivate", D(2026, 10, 5, 9), "GROWTH-M")])
E["down"] = planted("US", "ent", [("start", D(2026, 1, 15, 9), "SCALE-M"), ("downgrade", D(2026, 8, 10, 9), "GROWTH-M")])
E["up_ann"] = planted("GB", "mid", [("start", D(2025, 9, 9, 9), "TEAM-A"), ("upgrade", D(2026, 8, 20, 9), "SCALE-A")])
E["team"] = planted("US", "smb", [("start", D(2026, 4, 1, 9), "TEAM-M")])
E["edge_ov"] = planted("US", "smb", [("start", D(2026, 1, 10, 9), "STARTER-M")])
E["act"] = planted("US", "mid", [("start", D(2026, 1, 12, 9), "TEAM-M")])

# revenue-planted accounts: annual plan whose anniversaries fall outside the invoice window
def rplant(country, seg, month, day, **kw):
    return planted(country, seg, [("start", D(2025, month, day, 9), "SCALE-A")], plain=True, **kw)


RP = {}
RP["r1"] = rplant("US", "ent", 11, 3)
RP["r2"] = rplant("CA", "ent", 11, 4)
RP["r3"] = rplant("DE", "ent", 11, 5)
RP["r4"] = rplant("US", "ent", 11, 6)
RP["r5"] = rplant("US", "ent", 11, 7)
RP["r6"] = rplant("US", "ent", 11, 8)
RP["r7"] = rplant("US", "ent", 11, 9)
RP["r8"] = rplant("US", "ent", 11, 10, qa=True)
RP["r9"] = rplant("US", "ent", 11, 11)
RP["r10"] = rplant("US", "ent", 11, 12, test=1)

# usage-planted accounts: start long ago, fixed event counts, no random usage
def uplant(country, **kw):
    return planted(country, "mid", [("start", D(2025, 5, 2, 9), "TEAM-A")], **kw)


UP = {k: uplant("US") for k in ["ua", "ub", "uc", "uy", "ud1", "ud2", "ue", "u7"]}
UP["ut"] = uplant("US", test=1)

# ---------------------------------------------------------------- users
users = []


UCTR = [0]


def add_user(a, created, role="member", deleted=None):
    UCTR[0] += 1
    u = dict(id=f"USR-{UCTR[0]:05d}", acct=a["id"], created=created, role=role, deleted=deleted)
    u["email"] = f"u{UCTR[0]}@{a['email'].split('@')[1]}"
    users.append(u)
    a["users"].append(u)
    return u


for a in accounts:
    if a["managed"]:
        continue
    n = {"smb": R.randint(1, 4), "mid": R.randint(3, 8), "ent": R.randint(8, 20)}[a["segment"]]
    for j in range(n):
        c = a["signup"] if j == 0 else rand_ts(a["signup"], HORIZON)
        c = min(c, HORIZON - timedelta(seconds=1))
        dele = None
        if j > 0 and R.random() < 0.08:
            dele = c + timedelta(seconds=R.randrange(1, max(2, int((HORIZON - c).total_seconds()))))
            dele = min(dele, HORIZON - timedelta(seconds=1))
        add_user(a, c, "owner" if j == 0 else R.choice(["admin", "member", "member"]), dele)

for a in accounts:
    if a["managed"] and not a["users"]:
        c = a["events"][0][1] - timedelta(days=R.randint(0, 3)) if a["events"][0][1] < Q0 else a["signup"]
        add_user(a, min(c, a["signup"]), "owner")

# ---------------------------------------------------------------- usage events
UT = ["login", "report_run", "export", "api_call", "heartbeat"]
UW = [45, 25, 10, 14, 6]
uevents = []


def add_uev(u, ts, typ=None):
    uevents.append(dict(user=u, ts=ts, type=typ or R.choices(UT, UW)[0]))


for a in accounts:
    if a["managed"]:
        continue
    for u in a["users"]:
        if R.random() > (0.62 if a["events"] else 0.15):
            continue
        ws = max(u["created"], Q0)
        we = min(u["deleted"] or HORIZON, HORIZON)
        if we <= ws + timedelta(seconds=10):
            continue
        n = 1 + int(R.expovariate(1 / 2.2))
        ts = []
        if u["created"] >= Q0 and R.random() < 0.55:
            f = u["created"] + timedelta(seconds=R.randrange(int(13.9 * 86400)))
            ts.append(f)
        for _ in range(n - len(ts)):
            ts.append(rand_ts(ws, we))
        for t in ts:
            if ws <= t < we:
                add_uev(u, t)

PROT = []  # events whose type is fixed


def user_pool(a):
    return a["users"]


def mk_users(a, n, deleted_n=0, created=D(2025, 5, 3)):
    out = []
    for j in range(n):
        out.append(add_user(a, created, "owner" if j == 0 else "member"))
    dl = []
    for j in range(deleted_n):
        dl.append(add_user(a, created, "member", deleted=D(2026, 9, 20)))
    return out, dl


def fill_events(a, count, hb=0, deleted_count=0):
    act, dl = mk_users(a, 3, deleted_n=2 if deleted_count else 0)
    for _ in range(count):
        add_uev(R.choice(act), rand_ts(Q0, Q1), R.choices(UT[:4], UW[:4])[0])
    for _ in range(hb):
        add_uev(R.choice(act), rand_ts(Q0, Q1), "heartbeat")
    for _ in range(deleted_count):
        add_uev(R.choice(dl), rand_ts(Q0, D(2026, 9, 20)), R.choices(UT[:4], UW[:4])[0])


# accounts for planted usage must not hold the users added earlier (managed skip) -> add now
for a in accounts:
    a["users"] = [u for u in a["users"]]
for key, cnt in [("ua", 150), ("ub", 130), ("uc", 110), ("ud1", 80), ("ud2", 80), ("u7", 60)]:
    a = UP[key]
    a["users"] = [u for u in a["users"]]
    users[:] = [u for u in users if u["acct"] != a["id"]]
    a["users"] = []
    fill_events(a, cnt)
a = UP["uy"]; users[:] = [u for u in users if u["acct"] != a["id"]]; a["users"] = []
fill_events(a, 100, hb=200)
a = UP["ue"]; users[:] = [u for u in users if u["acct"] != a["id"]]; a["users"] = []
fill_events(a, 70, deleted_count=120)
a = UP["ut"]; users[:] = [u for u in users if u["acct"] != a["id"]]; a["users"] = []
fill_events(a, 400)

# activation / MAU edge users on account E["act"]
ae = E["act"]
users[:] = [u for u in users if u["acct"] != ae["id"]]
ae["users"] = []
S = timedelta(seconds=1)
x = add_user(ae, D(2026, 7, 1, 0, 0, 0)); add_uev(x, x["created"] + timedelta(days=14) - S, "login")
x = add_user(ae, D(2026, 7, 5, 8)); add_uev(x, x["created"] + timedelta(days=14), "login"); add_uev(x, x["created"] + timedelta(days=20), "export")
x = add_user(ae, D(2026, 8, 1, 9)); add_uev(x, x["created"] - timedelta(hours=1), "login"); add_uev(x, x["created"] + timedelta(days=1), "heartbeat")
x = add_user(ae, D(2026, 9, 30, 23)); add_uev(x, D(2026, 10, 10, 12), "report_run")
x = add_user(ae, D(2026, 10, 1, 0, 0, 0)); add_uev(x, D(2026, 10, 2, 8), "login")
x = add_user(ae, D(2026, 6, 30, 23, 59, 59)); add_uev(x, D(2026, 7, 2, 8), "login")
x = add_user(ae, D(2026, 8, 10, 9), deleted=D(2026, 8, 20)); add_uev(x, D(2026, 8, 11, 9), "login")
x = add_user(ae, D(2026, 8, 11, 9))
x = add_user(ae, D(2025, 6, 1)); add_uev(x, D(2026, 8, 31, 23, 59, 59), "login")
x = add_user(ae, D(2025, 6, 1)); add_uev(x, D(2026, 10, 1, 0, 0, 0), "login")
x = add_user(ae, D(2025, 6, 1)); add_uev(x, D(2026, 9, 1, 0, 0, 0), "login")
x = add_user(ae, D(2025, 6, 1)); add_uev(x, D(2026, 9, 15, 0, 0, 0), "heartbeat")

# ---------------------------------------------------------------- subscription state
for a in accounts:
    a["events"].sort(key=lambda e: e[1])


def state_at(a, T, inclusive=False):
    last = None
    for e in a["events"]:
        if e[1] < T or (inclusive and e[1] == T):
            last = e
    return last


def active(a, T):
    e = state_at(a, T)
    return e is not None and e[0] != "cancel"


def is_test(a):
    return bool(a["test"]) or a["email"].endswith("@" + QA)


# ---------------------------------------------------------------- invoices
invs = []   # true invoices


def add_inv(a, ts, typ, sub, disc=0, tax=None, status="paid", cur=None):
    cur = cur or a["cur"]
    if tax is None:
        tax = rhu(Fraction(sub - disc) * TAX[a["country"]])
    invs.append(dict(acct=a["id"], ts=ts, type=typ, cur=cur, sub=sub, disc=disc, tax=tax,
                     total=sub - disc + tax, status=status, planted=False))
    return invs[-1]


def usd_to_minor(cur, usd, ts):
    return rhu(Fraction(usd) * 10 ** EXP[cur] / rate(cur, ts))


def pick_status(ts):
    if ts >= Q1:
        return R.choices(["paid", "open", "draft", "void"], [60, 20, 18, 2])[0]
    p_open = 0.25 if ts >= D(2026, 9, 15) else 0.04
    r = R.random()
    if r < p_open:
        return "open"
    if r < p_open + 0.02:
        return "void"
    if r < p_open + 0.04:
        return "uncollectible"
    if r < p_open + 0.05 and Q0 <= ts < Q1:
        return "draft"
    return "paid"


def price_lines(a, ts, plan):
    iv, cents = PLANS[plan]
    sub = usd_to_minor(a["cur"], Fraction(cents, 100), ts)
    disc = rhu(Fraction(sub) / 10) if R.random() < 0.15 else 0
    return sub, disc


for a in accounts:
    if not a["events"] or a["plain"]:
        continue
    start = a["events"][0][1]
    iv = PLANS[a["events"][0][2]][0]
    dues = [start]
    if iv == "monthly":
        anchor = min(start.day, 28)
        y, m = start.year, start.month
        while True:
            m += 1
            if m > 12:
                y, m = y + 1, 1
            due = datetime(y, m, anchor, start.hour, start.minute, start.second)
            if due >= HORIZON:
                break
            dues.append(due)
    else:
        n = 1
        while datetime(start.year + n, start.month, start.day, start.hour, start.minute, start.second) < HORIZON:
            dues.append(datetime(start.year + n, start.month, start.day, start.hour, start.minute, start.second))
            n += 1
    for due in dues:
        if due < TBL0 or due >= HORIZON:
            continue
        e = state_at(a, due, inclusive=True)
        if e is None or e[0] == "cancel":
            continue
        sub, disc = price_lines(a, due, e[2])
        add_inv(a, due, "subscription", sub, disc, status=pick_status(due))
    # proration invoices for monthly upgrades
    for idx, e in enumerate(a["events"]):
        if e[0] == "upgrade" and e[2].endswith("-M") and TBL0 <= e[1] < HORIZON:
            old = a["events"][idx - 1][2]
            diff = Fraction(PLANS[e[2]][1] - PLANS[old][1], 100)
            first = e[1].date()
            dim = (date(first.year + (first.month == 12), first.month % 12 + 1, 1) - date(first.year, first.month, 1)).days
            rem = dim - first.day + 1
            usd = diff * rem / dim
            add_inv(a, e[1], "proration", usd_to_minor(a["cur"], usd, e[1]), 0, status=pick_status(e[1]))
    # overage
    if R.random() < 0.10:
        for (y, m) in [(2026, 5), (2026, 6), (2026, 7), (2026, 8), (2026, 9), (2026, 10)]:
            ts = D(y, m, 1, 6)
            if active(a, ts) and ts < HORIZON:
                add_inv(a, ts, "overage", usd_to_minor(a["cur"], Fraction(R.randint(500, 8000), 100), ts), 0, status=pick_status(ts))

# planted invoices
P = []   # payments


def planted_inv(a, ts, typ, minor, status="paid", cur=None):
    i = add_inv(a, ts, typ, minor, 0, status=status, cur=cur)
    i["planted"] = True
    return i


planted_inv(E["edge_ov"], D(2026, 9, 30, 23, 30), "overage", 1500)
planted_inv(E["edge_ov"], D(2026, 10, 1, 0, 30), "overage", 1500)
planted_inv(RP["r1"], D(2026, 8, 20, 10), "overage", 3800000)
planted_inv(RP["r2"], D(2026, 7, 8, 10), "overage", 4200000)
planted_inv(RP["r3"], D(2026, 8, 12, 10), "overage", 1950000)
planted_inv(RP["r4"], D(2026, 9, 5, 10), "overage", 2450000)
planted_inv(RP["r5"], D(2026, 7, 30, 10), "overage", 1525000)
planted_inv(RP["r6"], D(2026, 9, 30, 23, 30), "overage", 1525000)
planted_inv(RP["r7"], D(2026, 7, 2, 10), "overage", 1400000)
planted_inv(RP["r8"], D(2026, 8, 1, 10), "overage", 6000000)
planted_inv(RP["r9"], D(2026, 8, 9, 10), "overage", 10000000, status="void")
planted_inv(RP["r10"], D(2026, 9, 2, 10), "overage", 5500000)
# edge payments timezone plants: invoice in USD, payment at fixed UTC instants
tz_inv = []
for ts, pay in [(D(2026, 9, 30, 22), D(2026, 10, 1, 3, 10)), (D(2026, 6, 30, 22), D(2026, 7, 1, 4, 0)),
                (D(2026, 9, 30, 12), D(2026, 9, 30, 20, 0)), (D(2026, 7, 1, 1), D(2026, 7, 1, 7, 59, 59))]:
    i = planted_inv(E["edge_ov"], ts, "overage", 2000)
    i["fixed_pay"] = pay
    i["planted"] = True

invs.sort(key=lambda i: (i["ts"], i["acct"]))
for n, i in enumerate(invs, 1):
    i["id"] = f"INV-{n:06d}"

# ---------------------------------------------------------------- payments
pays = []


def add_pay(inv, n, ts, status, amount=None):
    pays.append(dict(inv=inv["id"], n=n, ts=ts, status=status,
                     amount=inv["total"] if amount is None else amount, planted=inv["planted"]))


for i in invs:
    if i["status"] in ("draft", "void"):
        continue
    if i.get("fixed_pay"):
        add_pay(i, 1, i["fixed_pay"], "succeeded")
        continue
    if i["planted"]:
        if i["status"] == "paid":
            add_pay(i, 1, i["ts"] + timedelta(hours=R.randint(1, 20)), "succeeded")
        continue
    if i["status"] == "paid":
        nf = R.choices([0, 1, 2], [80, 15, 5])[0]
        t = i["ts"] + (timedelta(seconds=R.randrange(1800)) if R.random() < 0.7 else timedelta(seconds=R.randrange(3 * 86400)))
        times = [t + timedelta(seconds=j * 86400 + R.randrange(3600)) for j in range(nf + 1)]
    elif i["status"] == "uncollectible":
        nf = R.randint(2, 3)
        t = i["ts"] + timedelta(seconds=R.randrange(3 * 86400))
        times = [t + timedelta(seconds=j * 86400 + R.randrange(3600)) for j in range(nf)]
    else:
        nf = R.choice([0, 0, 1, 2])
        t = i["ts"] + timedelta(seconds=R.randrange(3 * 86400))
        times = [t + timedelta(seconds=j * 86400 + R.randrange(3600)) for j in range(nf)]
    for k, tm in enumerate(times):
        tm = min(tm, HORIZON - timedelta(seconds=R.randrange(1, 7200)))
        ok = i["status"] == "paid" and k == len(times) - 1
        add_pay(i, k + 1, tm, "succeeded" if ok else "failed")

# some Q3 payments right at the quarter edges for the timezone trap (natural ones exist too)
pays.sort(key=lambda p: (p["ts"], p["inv"], p["n"]))
for n, p in enumerate(pays, 1):
    p["id"] = f"PAY-{n:06d}"
INV = {i["id"]: i for i in invs}

# ---------------------------------------------------------------- refunds
refunds = []
for p in pays:
    if p["status"] != "succeeded" or p["planted"]:
        continue
    prob = 0.25 if MIG0 <= p["ts"] < MIG1 else 0.05
    if R.random() >= prob:
        continue
    total = p["amount"]
    parts = [R.choice([Fraction(1, 4), Fraction(1, 2), Fraction(1)])]
    two = R.random() < 0.3 and total >= 20
    if two:
        a1 = R.choice([Fraction(1, 4), Fraction(1, 2)])
        parts = [a1, R.choice([Fraction(1, 4), Fraction(1, 2)])]
        if sum(parts) > 1:
            parts = [Fraction(1, 2), Fraction(1, 2)]
    for fr in parts:
        t = p["ts"] + timedelta(days=1, seconds=R.randrange(49 * 86400))
        if t >= HORIZON:
            continue
        refunds.append(dict(pay=p["id"], ts=t, amount=max(1, rhu(total * fr)),
                            reason=R.choice(["duplicate_charge", "goodwill", "cancellation", "service_issue"])))
# boundary refunds on planted payment of edge_ov overage (first planted payment is 2026-09-30 tz row)
bp = [p for p in pays if p["planted"] and INV[p["inv"]]["acct"] == E["edge_ov"]["id"] and p["status"] == "succeeded"]
bp.sort(key=lambda p: p["ts"])
refunds.append(dict(pay=bp[0]["id"], ts=D(2026, 9, 30, 23, 59, 0), amount=500, reason="goodwill"))
refunds.append(dict(pay=bp[0]["id"], ts=D(2026, 10, 1, 0, 0, 0), amount=700, reason="goodwill"))
refunds.append(dict(pay=bp[1]["id"], ts=D(2026, 7, 1, 0, 0, 0), amount=900, reason="goodwill"))
refunds.sort(key=lambda r: (r["ts"], r["pay"]))
for n, r in enumerate(refunds, 1):
    r["id"] = f"RF-{n:05d}"
PAY = {p["id"]: p for p in pays}

# ---------------------------------------------------------------- tickets
tickets = []
SLA = {"urgent": 1, "high": 4, "normal": 24, "low": 72}


def add_ticket(a, opened, pri, resp_s, region=None, deleted=None, closed=True):
    fr = opened + timedelta(seconds=resp_s) if resp_s is not None else None
    cl = None
    if fr and closed:
        cl = min(fr + timedelta(seconds=R.randrange(3600, 5 * 86400)), HORIZON - S)
        if cl < fr:
            cl = fr
    tickets.append(dict(acct=a["id"], opened=opened, region=region or REGION[a["country"]], pri=pri,
                        channel=R.choice(["email", "chat", "web"]), fr=fr, closed=cl, deleted=deleted))


pool = [a for a in accounts if a["events"]]
for _ in range(1750):
    a = R.choice(pool)
    o = rand_ts(TBL0, HORIZON)
    pri = R.choices(list(SLA), [5, 20, 55, 20])[0]
    if R.random() < 0.04:
        rs = None
    else:
        rs = int(SLA[pri] * 3600 * R.lognormvariate(-0.8, 0.9))
        rs = max(rs, 20)
    dl = o + timedelta(days=1) if R.random() < 0.03 else None
    add_ticket(a, o, pri, rs, deleted=dl, closed=o < D(2026, 10, 8))
    if tickets[-1]["fr"] and tickets[-1]["fr"] >= HORIZON:
        tickets[-1]["fr"] = None
        tickets[-1]["closed"] = None
# planted ticket edges (on E["act"] and a test account)
ta = E["act"]
add_ticket(ta, D(2026, 6, 30, 23, 59, 59), "normal", 3600)
add_ticket(ta, D(2026, 7, 1, 0, 0, 0), "normal", 24 * 3600)            # exactly SLA, no breach
add_ticket(ta, D(2026, 7, 1, 0, 0, 1), "normal", 24 * 3600 + 1)        # one second over
add_ticket(ta, D(2026, 9, 30, 23, 59, 59), "urgent", 3601)             # breach
add_ticket(ta, D(2026, 10, 1, 0, 0, 0), "urgent", 600)                 # Q4
add_ticket(ta, D(2026, 8, 3, 9), "urgent", 3600)                       # exactly 1h
add_ticket(ta, D(2026, 8, 4, 9), "high", None)                         # unanswered
add_ticket(ta, D(2026, 8, 5, 9), "low", 2 * 3600, deleted=D(2026, 8, 6))
add_ticket(ta, D(2026, 8, 6, 9), "normal", 7200, region="EMEA")
add_ticket(UP["ut"], D(2026, 8, 7, 9), "normal", 600)
tickets.sort(key=lambda t: (t["opened"], t["acct"]))
for n, t in enumerate(tickets, 1):
    t["id"] = f"T-{n:06d}"

# ---------------------------------------------------------------- expected values
def in_q(t):
    return Q0 <= t < Q1


nt = {a["id"] for a in accounts if not is_test(a)}
EXPECTED = {}

# revenue
BILLED = ("paid", "open", "uncollectible")
bill = [i for i in invs if i["acct"] in nt and i["status"] in BILLED and in_q(i["ts"])]


def usd_net(i):
    return Fraction(i["sub"] - i["disc"], 10 ** EXP[i["cur"]]) * rate(i["cur"], i["ts"])


EXPECTED["billed_revenue_usd"] = r2(sum(usd_net(i) for i in bill))
EXPECTED["billed_revenue_by_type"] = {t: r2(sum((usd_net(i) for i in bill if i["type"] == t), Fraction(0))) for t in ["subscription", "proration", "overage"]}
EXPECTED["billed_revenue_by_currency"] = {c: r2(sum((usd_net(i) for i in bill if i["cur"] == c), Fraction(0))) for c in ["USD", "EUR", "GBP", "CAD", "JPY"]}
EXPECTED["tax_billed_usd"] = r2(sum(Fraction(i["tax"], 10 ** EXP[i["cur"]]) * rate(i["cur"], i["ts"]) for i in bill))
cash = [p for p in pays if p["status"] == "succeeded" and in_q(p["ts"]) and INV[p["inv"]]["acct"] in nt]
EXPECTED["cash_collected_usd"] = r2(sum(Fraction(p["amount"], 10 ** EXP[INV[p["inv"]]["cur"]]) * rate(INV[p["inv"]]["cur"], p["ts"]) for p in cash))
rf = [r for r in refunds if in_q(r["ts"]) and INV[PAY[r["pay"]]["inv"]]["acct"] in nt]
EXPECTED["refunds_usd"] = r2(sum(Fraction(r["amount"], 10 ** EXP[INV[PAY[r["pay"]]["inv"]]["cur"]]) * rate(INV[PAY[r["pay"]]["inv"]]["cur"], r["ts"]) for r in rf))
EXPECTED["refund_count"] = len(rf)
op = [i for i in invs if i["acct"] in nt and i["status"] == "open" and i["ts"] < Q1]
EXPECTED["open_receivables_usd"] = r2(sum(Fraction(i["total"], 10 ** EXP[i["cur"]]) * rate(i["cur"], date(2026, 9, 30)) for i in op))
per = {}
for i in bill:
    per[i["acct"]] = per.get(i["acct"], Fraction(0)) + usd_net(i)
rank = sorted(((rhu(v * 100), k) for k, v in per.items()), key=lambda x: (-x[0], x[1]))[:5]
EXPECTED["top_accounts_by_revenue"] = [{"account_id": k, "revenue_usd": c / 100} for c, k in rank]

# customers / mrr
cust = [a for a in accounts if a["id"] in nt and a["events"]]
act0 = [a for a in cust if active(a, Q0)]
act1 = [a for a in cust if active(a, Q1)]
EXPECTED["active_customers_start"] = len(act0)
EXPECTED["active_customers_end"] = len(act1)
EXPECTED["new_customers"] = sum(1 for a in cust if in_q(a["events"][0][1]))
churned = [a for a in act0 if not active(a, Q1)]
EXPECTED["churned_customers"] = len(churned)
EXPECTED["logo_churn_rate_pct"] = r2(Fraction(len(churned), len(act0)) * 100)


def mrr(a, T):
    e = state_at(a, T)
    return monthly_usd(e[2]) if e and e[0] != "cancel" else Fraction(0)


EXPECTED["mrr_end_usd"] = r2(sum(mrr(a, Q1) for a in cust))
br = dict(new=Fraction(0), reactivation=Fraction(0), expansion=Fraction(0), contraction=Fraction(0), churn=Fraction(0))
for a in cust:
    s, e = mrr(a, Q0), mrr(a, Q1)
    if s == 0 and e > 0:
        br["new" if in_q(a["events"][0][1]) else "reactivation"] += e
    elif s > 0 and e == 0:
        br["churn"] -= s
    elif s > 0 and e > s:
        br["expansion"] += e - s
    elif s > 0 and e < s:
        br["contraction"] += e - s
EXPECTED["mrr_bridge_usd"] = {k: r2(v) for k, v in br.items()}
fam = {"starter": 0, "growth": 0, "scale": 0}
for a in act1:
    fam[fam_of(state_at(a, Q1)[2])] += 1
EXPECTED["customers_by_plan_family_end"] = fam
pro = Fraction(0)
for a in cust:
    for idx, e in enumerate(a["events"]):
        if e[0] == "upgrade" and in_q(e[1]) and e[2].endswith("-M"):
            diff = Fraction(PLANS[e[2]][1] - PLANS[a["events"][idx - 1][2]][1], 100)
            dd = e[1].date()
            nxt = date(dd.year + (dd.month == 12), dd.month % 12 + 1, 1)
            dim = (nxt - date(dd.year, dd.month, 1)).days
            pro += diff * ((nxt - dd).days) / dim
EXPECTED["upgrade_proration_usd"] = r2(pro)

# support
tk = [t for t in tickets if t["acct"] in nt and t["deleted"] is None and in_q(t["opened"])]
EXPECTED["tickets_opened"] = len(tk)
hrs = sorted(Fraction(int((t["fr"] - t["opened"]).total_seconds()), 3600) for t in tk if t["fr"])
m = len(hrs)
EXPECTED["median_first_response_hours"] = r2(hrs[m // 2] if m % 2 else (hrs[m // 2 - 1] + hrs[m // 2]) / 2)
br_n = sum(1 for t in tk if t["fr"] is None or (t["fr"] - t["opened"]).total_seconds() > SLA[t["pri"]] * 3600)
EXPECTED["sla_breach_pct"] = r2(Fraction(br_n, len(tk)) * 100)

# usage
UCOUNT = ("login", "report_run", "export", "api_call")
UID = {u["id"]: u for u in users}
good = [e for e in uevents if e["type"] in UCOUNT and e["user"]["deleted"] is None and e["user"]["acct"] in nt]
EXPECTED["monthly_active_users_sep"] = len({e["user"]["id"] for e in good if D(2026, 9, 1) <= e["ts"] < Q1})
newu = [u for u in users if u["deleted"] is None and u["acct"] in nt and in_q(u["created"])]
byu = {}
for e in good:
    byu.setdefault(e["user"]["id"], []).append(e["ts"])
actn = sum(1 for u in newu if any(u["created"] <= t < u["created"] + timedelta(days=14) for t in byu.get(u["id"], [])))
EXPECTED["activation_rate_pct"] = r2(Fraction(actn, len(newu)) * 100)
EXPECTED["events_by_type"] = {t: sum(1 for e in good if e["type"] == t and in_q(e["ts"])) for t in UCOUNT}
cnt = {}
for e in good:
    if in_q(e["ts"]):
        cnt[e["user"]["acct"]] = cnt.get(e["user"]["acct"], 0) + 1
EXPECTED["top_accounts_by_usage"] = [{"account_id": k, "events": v} for k, v in sorted(cnt.items(), key=lambda x: (-x[1], x[0]))[:5]]

ORDER = ["billed_revenue_usd", "billed_revenue_by_type", "billed_revenue_by_currency", "tax_billed_usd",
         "cash_collected_usd", "refunds_usd", "refund_count", "open_receivables_usd", "top_accounts_by_revenue",
         "active_customers_start", "active_customers_end", "new_customers", "churned_customers",
         "logo_churn_rate_pct", "mrr_end_usd", "mrr_bridge_usd", "customers_by_plan_family_end",
         "upgrade_proration_usd", "tickets_opened", "median_first_response_hours", "sla_breach_pct",
         "monthly_active_users_sep", "activation_rate_pct", "events_by_type", "top_accounts_by_usage"]
EXPECTED = {k: EXPECTED[k] for k in ORDER}

# ---------------------------------------------------------------- write csvs
def write(name, header, rows):
    with open(FIX / name, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    return len(rows)


counts = {}
counts["accounts"] = write("accounts.csv", ["account_id", "company_name", "country", "segment", "billing_currency", "billing_email", "signup_at", "is_test"],
    [(a["id"], a["name"], a["country"], a["segment"], a["cur"], a["email"], fmt(a["signup"]), a["test"]) for a in accounts])
counts["users"] = write("users.csv", ["user_id", "account_id", "email", "role", "created_at", "deleted_at"],
    [(u["id"], u["acct"], u["email"], u["role"], fmt(u["created"]), fmt(u["deleted"])) for u in users])
counts["plans"] = write("plans.csv", ["plan_code", "billing_interval", "price_usd_cents"], [(k, v[0], v[1]) for k, v in PLANS.items()])
evs = sorted(((e[1], a["id"], e) for a in accounts for e in a["events"]), key=lambda x: (x[0], x[1]))
counts["subscription_events"] = write("subscription_events.csv", ["event_id", "account_id", "event_ts", "event_type", "plan_code"],
    [(f"SE-{n:05d}", aid, fmt(ts), e[0], e[2]) for n, (ts, aid, e) in enumerate(evs, 1)])


def inv_row(i, batch):
    cur = "USD" if (i["cur"] == "CAD" and i["ts"] < CADFIX) else i["cur"]
    return (i["id"], i["acct"], fmt(i["ts"]), i["type"], cur, i["sub"], i["disc"], i["tax"], i["total"], i["status"], batch)


rows = [inv_row(i, "orig") for i in invs]
rows += [inv_row(i, "mig2") for i in invs if MIG0 <= i["ts"] < MIG1]
counts["invoices"] = write("invoices.csv", ["invoice_id", "account_id", "issued_at", "invoice_type", "currency", "subtotal_minor", "discount_minor", "tax_minor", "total_minor", "status", "loaded_batch"], rows)


def pay_row(p, batch):
    return (p["id"], p["inv"], p["n"], fmt(p["ts"] - timedelta(hours=8)), p["amount"], p["status"], batch)


rows = [pay_row(p, "orig") for p in pays] + [pay_row(p, "mig2") for p in pays if MIG0 <= p["ts"] < MIG1]
counts["payments"] = write("payments.csv", ["payment_id", "invoice_id", "attempt_no", "attempted_at_local", "amount_minor", "status", "loaded_batch"], rows)
counts["refunds"] = write("refunds.csv", ["refund_id", "payment_id", "refunded_at", "amount_minor", "reason"],
    [(r["id"], r["pay"], fmt(r["ts"]), r["amount"], r["reason"]) for r in refunds])
counts["support_tickets"] = write("support_tickets.csv", ["ticket_id", "account_id", "opened_at", "region", "priority", "channel", "first_response_at", "closed_at", "deleted_at"],
    [(t["id"], t["acct"], fmt(t["opened"]), t["region"], t["pri"], t["channel"], fmt(t["fr"]), fmt(t["closed"]), fmt(t["deleted"])) for t in tickets])
uevents.sort(key=lambda e: (e["ts"], e["user"]["id"]))
counts["usage_events"] = write("usage_events.csv", ["event_id", "user_id", "account_id", "event_ts", "event_type"],
    [(f"EVT-{n:06d}", e["user"]["id"], e["user"]["acct"], fmt(e["ts"]), e["type"]) for n, e in enumerate(uevents, 1)])
counts["fx_rates"] = write("fx_rates.csv", ["rate_date", "currency", "usd_per_unit"], fx_rows)

(CASE / "hidden" / "expected.json").write_text(json.dumps(EXPECTED, indent=1) + "\n")
chk = CASE / "hidden" / "check.py"
if chk.exists():
    txt = chk.read_text()
    block = "# BEGIN EXPECTED\nEXPECTED = " + json.dumps(EXPECTED, indent=1) + "\n# END EXPECTED"
    txt = re.sub(r"# BEGIN EXPECTED.*?# END EXPECTED", lambda m: block, txt, flags=re.S)
    chk.write_text(txt)

print(json.dumps(counts), sum(counts.values()))
print(json.dumps(EXPECTED, indent=1))
