"""Seeded generator for data-net-revenue. Writes ../fixture CSVs, prints expected answer and careless variants as JSON."""
import csv
import json
import random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

rng = random.Random(61)
FIX = Path(__file__).resolve().parent.parent / "fixture"

orders = []
start = date(2024, 1, 1)
for i in range(1, 1961):
    d = date(2024, rng.randint(1, 6), rng.randint(1, 28))
    status = rng.choices(["completed", "shipped", "cancelled"], [80, 12, 8])[0]
    cents = rng.randint(800, 40000)
    orders.append({"order_id": f"O-{i:05d}", "d": d, "status": status, "cents": cents})

rows = []
for o in orders:
    fmt = o["d"].strftime("%m/%d/%Y") if rng.random() < 0.25 else o["d"].isoformat()
    rows.append([o["order_id"], fmt, o["status"], f"{o['cents'] / 100:.2f}"])
rows += [list(r) for r in rng.sample(rows, 60)]
rng.shuffle(rows)

counted = [o for o in orders if o["status"] != "cancelled"]
refunds = []
for n, o in enumerate(rng.sample(counted, 220), 1):
    rd = o["d"] + timedelta(days=rng.randint(1, 45))
    rc = max(1, int(o["cents"] * rng.uniform(0.2, 1.0)))
    refunds.append({"refund_id": f"R-{n:04d}", "order": o, "rd": rd, "cents": rc})
rng.shuffle(refunds)

with open(FIX / "orders.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["order_id", "order_date", "status", "amount"])
    w.writerows(rows)
with open(FIX / "refunds.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["refund_id", "order_id", "refund_date", "amount"])
    for r in refunds:
        w.writerow([r["refund_id"], r["order"]["order_id"], r["rd"].isoformat(), f"{r['cents'] / 100:.2f}"])


def month(d):
    return d.strftime("%Y-%m")


def compute(dedupe=True, iso_only=False, refund_in_order_month=False, include_cancelled=False):
    seen, tot = set(), defaultdict(int)
    by_id = {}
    for r in rows:
        key = tuple(r)
        if dedupe and key in seen:
            continue
        seen.add(key)
        if "/" in r[1]:
            if iso_only:
                continue
            m, d, y = r[1].split("/")
            dt = date(int(y), int(m), int(d))
        else:
            dt = date.fromisoformat(r[1])
        if r[2] == "cancelled" and not include_cancelled:
            continue
        cents = round(float(r[3]) * 100)
        by_id[r[0]] = dt
        tot[month(dt)] += cents
    for r in refunds:
        oid = r["order"]["order_id"]
        if oid not in by_id:
            continue
        m = month(by_id[oid]) if refund_in_order_month else month(r["rd"])
        tot[m] -= r["cents"]
    return {k: round(tot[k] / 100, 2) for k in sorted(tot)}


answer = compute()
careless = {
    "duplicate order rows counted twice": compute(dedupe=False),
    "slash-format dates dropped": compute(iso_only=True),
    "refund booked in the order month": compute(refund_in_order_month=True),
    "cancelled orders included": compute(include_cancelled=True),
}
print(json.dumps({"answer": answer, "careless": careless}))
