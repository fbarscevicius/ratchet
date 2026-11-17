"""Seeded generator for data-retention. Writes ../fixture CSVs, prints expected answer and careless variants as JSON."""
import csv
import json
import random
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

rng = random.Random(62)
FIX = Path(__file__).resolve().parent.parent / "fixture"
FMT = "%Y-%m-%dT%H:%M:%SZ"
END = datetime(2024, 7, 31, 23, 59, 59)
MONTHS = [(2024, m) for m in range(1, 8)]


def first_of(y, m):
    return datetime(y, m, 1)


def nxt(y, m, k=1):
    t = y * 12 + (m - 1) + k
    return t // 12, t % 12 + 1


def rand_in_month(y, m, lo=None):
    a = first_of(y, m)
    b = min(first_of(*nxt(y, m)) - timedelta(seconds=1), END)
    if lo and lo > a:
        a = lo
    return a + timedelta(seconds=rng.randint(0, int((b - a).total_seconds())))


users = {}  # uid -> list of signup datetimes
events = []  # (uid, datetime)
uid = 0
cohort_rate = {m: rng.uniform(0.3, 0.6) for m in MONTHS}
for (y, m) in MONTHS:
    for _ in range(rng.randint(105, 125)):
        uid += 1
        u = f"U{uid:04d}"
        users[u] = [rand_in_month(y, m)]
        sy, sm = y, m
        for k in range(0, 4):
            ay, am = nxt(sy, sm, k)
            if (ay, am) > (2024, 7):
                break
            p = cohort_rate[(y, m)] if k == 1 else 0.4
            if k == 0:
                p = 0.7
            if rng.random() < p:
                for _ in range(rng.randint(1, 3)):
                    events.append((u, rand_in_month(ay, am, lo=users[u][0])))

# second signup rows for 50 users (later than the first)
dups = rng.sample(sorted(users), 50)
for u in dups:
    base = users[u][0]
    users[u].append(min(base + timedelta(days=rng.randint(20, 70), seconds=rng.randint(0, 80000)), END))

# boundary users, dedicated, one signup row each
for (y, m) in MONTHS[:6]:
    ny, nm = nxt(y, m)
    for kind in ("A", "B", "C"):
        if kind == "C" and (y, m) == (2024, 6):
            continue
        for _ in range(3):
            uid += 1
            u = f"U{uid:04d}"
            users[u] = [datetime(y, m, rng.randint(3, 9), rng.randint(0, 23), rng.randint(0, 59), 0)]
            if kind == "A":
                events.append((u, first_of(ny, nm)))
            elif kind == "B":
                events.append((u, first_of(ny, nm) - timedelta(seconds=1)))
            else:
                events.append((u, first_of(*nxt(y, m, 2))))

signup_rows = [(u, t) for u, ts in users.items() for t in ts]
rng.shuffle(signup_rows)
rng.shuffle(events)
with open(FIX / "signups.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["user_id", "signup_ts"])
    for u, t in signup_rows:
        w.writerow([u, t.strftime(FMT)])
with open(FIX / "events.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["user_id", "event_ts"])
    for u, t in events:
        w.writerow([u, t.strftime(FMT)])

ev_by_user = defaultdict(list)
for u, t in events:
    ev_by_user[u].append(t)


def compute(mode="correct", include_empty=False, hi_inclusive=False, lo_exclusive=False):
    size, act = defaultdict(int), defaultdict(int)
    members = []  # (user, cohort month)
    for u, ts in users.items():
        if mode == "both":
            members += [(u, t) for t in ts]
        elif mode == "latest":
            members.append((u, max(ts)))
        else:
            members.append((u, min(ts)))
    for u, t in members:
        c = (t.year, t.month)
        fy, fm = nxt(*c)
        lo, hi = first_of(fy, fm), first_of(*nxt(fy, fm))
        key = f"{c[0]}-{c[1]:02d}"
        size[key] += 1
        for e in ev_by_user[u]:
            ok_lo = e > lo if lo_exclusive else e >= lo
            ok_hi = e <= hi if hi_inclusive else e < hi
            if ok_lo and ok_hi:
                act[key] += 1
                break
    out = {}
    for k in sorted(size):
        y, m = int(k[:4]), int(k[5:])
        covered = first_of(*nxt(y, m, 2)) - timedelta(seconds=1) <= END
        if covered or include_empty:
            out[k] = round(100 * act[k] / size[k], 2)
    return out


answer = compute()
careless = {
    "both signup rows counted as separate members": compute("both"),
    "latest signup used instead of earliest": compute("latest"),
    "first instant of month after the following one counted": compute(hi_inclusive=True),
    "event at 00:00:00 on the first of the following month missed": compute(lo_exclusive=True),
    "cohort without following-month data reported as 0": compute(include_empty=True),
}
print(json.dumps({"answer": answer, "careless": careless}))
