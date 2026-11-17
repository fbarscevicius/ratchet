"""Derive answer.json from orders.csv and refunds.csv in the directory given (default: current)."""
import csv
import json
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

d = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
seen, month_of, tot = set(), {}, defaultdict(Decimal)
for r in csv.DictReader(open(d / "orders.csv", newline="")):
    key = tuple(r.values())
    if key in seen:
        continue
    seen.add(key)
    if r["status"] not in ("completed", "shipped"):
        continue
    s = r["order_date"]
    ym = f"{s[6:10]}-{s[0:2]}" if "/" in s else s[:7]
    month_of[r["order_id"]] = ym
    tot[ym] += Decimal(r["amount"])
for r in csv.DictReader(open(d / "refunds.csv", newline="")):
    tot[r["refund_date"][:7]] -= Decimal(r["amount"])
(d / "answer.json").write_text(json.dumps({k: float(tot[k]) for k in sorted(tot)}))
