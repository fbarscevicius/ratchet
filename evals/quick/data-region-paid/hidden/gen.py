"""Seeded generator for data-region-paid. Writes ../fixture CSVs, prints expected answer and careless variants as JSON."""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

rng = random.Random(63)
FIX = Path(__file__).resolve().parent.parent / "fixture"

customers = []
for i in range(1, 301):
    region = "" if rng.random() < 0.13 else rng.choice(["North", "South", "East", "West"])
    customers.append((f"C{i:04d}", f"Customer {i}", region))
region_of = {c[0]: (c[2] or "unknown") for c in customers}

lines, payments = [], []
order_cust, nlines = {}, {}
pid = 0
for i in range(1, 1201):
    oid = f"SO-{i:05d}"
    cust = rng.choice(customers)[0]
    order_cust[oid] = cust
    n = rng.randint(1, 4)
    nlines[oid] = n
    for ln in range(1, n + 1):
        lines.append([oid, cust, ln, f"SKU-{rng.randint(100, 160)}", f"{rng.randint(500, 9000) / 100:.2f}"])
    for _ in range(rng.choices([0, 1, 2, 3], [5, 50, 30, 15])[0]):
        pid += 1
        st = rng.choices(["paid", "failed", "pending"], [65, 20, 15])[0]
        payments.append([f"P-{pid:05d}", oid, f"{rng.randint(500, 30000) / 100:.2f}", st])
rng.shuffle(lines)
rng.shuffle(payments)

for name, header, data in (
    ("customers.csv", ["customer_id", "name", "region"], customers),
    ("orders.csv", ["order_id", "customer_id", "line_no", "sku", "line_amount"], lines),
    ("payments.csv", ["payment_id", "order_id", "amount", "status"], payments),
):
    with open(FIX / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(data)


def compute(statuses=("paid",), fanout=False, drop_unknown=False):
    tot = defaultdict(int)
    for _, oid, amt, st in payments:
        if st not in statuses:
            continue
        r = region_of[order_cust[oid]]
        if drop_unknown and r == "unknown":
            continue
        tot[r] += round(float(amt) * 100) * (nlines[oid] if fanout else 1)
    return {k: round(tot[k] / 100, 2) for k in sorted(tot)}


answer = compute()
careless = {
    "join fans out over order lines": compute(fanout=True),
    "failed payments included": compute(statuses=("paid", "failed")),
    "customers without region dropped": compute(drop_unknown=True),
}
print(json.dumps({"answer": answer, "careless": careless}))
