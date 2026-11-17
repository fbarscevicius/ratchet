"""Derive answer.json from the three CSVs in the directory given (default: current)."""
import csv
import json
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

d = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
region = {r["customer_id"]: r["region"] or "unknown" for r in csv.DictReader(open(d / "customers.csv", newline=""))}
cust = {r["order_id"]: r["customer_id"] for r in csv.DictReader(open(d / "orders.csv", newline=""))}
tot = defaultdict(Decimal)
for r in csv.DictReader(open(d / "payments.csv", newline="")):
    if r["status"] == "paid":
        tot[region[cust[r["order_id"]]]] += Decimal(r["amount"])
(d / "answer.json").write_text(json.dumps({k: float(tot[k]) for k in sorted(tot)}))
