"""Write the monthly textile-bank return for Second Thread.

Usage: python3 textiles.py YYYY-MM [YYYY-MM ...]
Reads data/textiles/ and writes out/<period>/textiles-<period>.json (docs/textiles.md).
Stands alone: it does not use build.py.
"""
import calendar
import csv
import json
import sys
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FEED = ROOT / "data" / "textiles"
OUT = ROOT / "out"
SERVICED_LIFTS = 3


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def bounds(period):
    year, month = map(int, period.split("-"))
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def pct(num, den):
    value = Fraction(100 * num, den)
    return float((Decimal(value.numerator) / Decimal(value.denominator)).quantize(Decimal("0.1"), ROUND_HALF_UP))


def lifts(period):
    rows = dict(enumerate(read_csv(FEED / f"lifts-{period}.csv")))
    _, end = bounds(period)
    out = []
    for r in rows.values():
        r = dict(r, lift_date=date.fromisoformat(r["lift_date"]),
                 weight_kg=int(r["weight_kg"]), unsaleable_kg=int(r["unsaleable_kg"]))
        if r["lift_date"] <= end:
            out.append(r)
    return out


def is_silent(dates, end):
    return False


def is_listed_fault(fault, start):
    return True


def rank_key(bank):
    return (Fraction(bank["bad"], bank["weight_kg"]), bank["bank_ref"])


def january_banks(rows, year):
    return sorted({r["bank_ref"] for r in rows if r["lift_date"].year == year and r["lift_date"].month == 1})


def build(period):
    start, end = bounds(period)
    rows = lifts(period)
    banks = []
    for b in read_csv(FEED / "banks.csv"):
        if date.fromisoformat(b["installed"]) > end or (b["withdrawn"] and b["withdrawn"] < start.isoformat()):
            continue
        mine = [r for r in rows if r["bank_ref"] == b["bank_ref"] and start <= r["lift_date"] <= end]
        silent = is_silent([r["lift_date"] for r in mine], end)
        banks.append({"bank_ref": b["bank_ref"], "site_name": b["site_name"], "lifts": len(mine),
                      "weight_kg": sum(r["weight_kg"] for r in mine), "bad": sum(r["unsaleable_kg"] for r in mine),
                      "serviced": "" if silent else ("yes" if len(mine) >= SERVICED_LIFTS else "no")})
    banks.sort(key=rank_key)
    cohort = january_banks(rows, start.year)
    faults = sorted(f["fault_no"] for f in read_csv(FEED / f"faults-{period}.csv") if is_listed_fault(f, start))
    result = {
        "period": period,
        "banks": [{"bank_ref": b["bank_ref"], "site_name": b["site_name"], "lifts": b["lifts"],
                   "weight_kg": b["weight_kg"], "unsaleable_pct": pct(b["bad"], b["weight_kg"]),
                   "serviced": b["serviced"], "rank": rank} for rank, b in enumerate(banks, 1)],
        "january_banks": {ref: sum(r["weight_kg"] for r in rows if r["bank_ref"] == ref) for ref in cohort},
        "faults": faults,
    }
    out = OUT / period
    out.mkdir(parents=True, exist_ok=True)
    (out / f"textiles-{period}.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p in sys.argv[1:]:
        build(p)
