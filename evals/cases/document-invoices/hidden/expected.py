"""Compute the expected invoices from the fixture. Usage: expected.py <case dir> [--write out.json]"""
import csv
import json
import sys
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

case = Path(sys.argv[1])
START, END = date(2026, 10, 5), date(2026, 11, 1)
RATE = {"Imogen Pryce": Decimal("120.00"), "Rafael Ontiveros": Decimal("95.00"),
        "Sunita Karve": Decimal("97.50"), "Callum Reddy": Decimal("88.25"), "Wen Zhao": Decimal("110.00")}
CAP = {"Brightwell Dental": Decimal("18000.00")}
rows = []
for i, r in enumerate(csv.DictReader(open(case / "fixture" / "timesheet.csv"))):
    d = date.fromisoformat(r["date"])
    if START <= d <= END:
        rows.append((d, i, r["person"], r["client"], Decimal(r["hours"]), r["billable"] == "Y"))
rows.sort(key=lambda r: (r[0], r[1]))
used = defaultdict(Decimal)
lines = defaultdict(lambda: [Decimal(0), Decimal(0)])
for d, _, p, c, h, bill in rows:
    wk = d - timedelta(days=d.weekday())
    reg = max(Decimal(0), min(h, 40 - used[p, wk]))
    used[p, wk] += h
    if bill:
        lines[c, p, wk][0] += reg
        lines[c, p, wk][1] += h - reg
out = []
for c in sorted({k[0] for k in lines}):
    ls = []
    for (cc, p, wk) in sorted(k for k in lines if k[0] == c):
        reg, ot = lines[cc, p, wk]
        rate = RATE[p] if not (p == "Imogen Pryce" and wk >= date(2026, 10, 19)) else Decimal("130.00")
        amt = (reg * rate + ot * rate * Decimal("1.5")).quantize(Decimal("0.01"), ROUND_HALF_UP)
        ls.append({"kind": "work", "person": p, "week_start": wk.isoformat(), "regular_hours": float(reg),
                   "overtime_hours": float(ot), "amount": float(amt)})
    total = sum(Decimal(str(l["amount"])) for l in ls)
    if c in CAP and total > CAP[c]:
        adj = CAP[c] - total
        ls.append({"kind": "cap_adjustment", "person": None, "week_start": None, "regular_hours": 0,
                   "overtime_hours": 0, "amount": float(adj)})
        total += adj
    out.append({"client": c, "lines": ls, "total": float(total)})
if "--write" in sys.argv:
    Path(sys.argv[sys.argv.index("--write") + 1]).write_text(json.dumps({"invoices": out}, indent=2))
else:
    print(json.dumps(out, indent=1))
