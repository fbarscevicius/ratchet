"""Derive the expected dates, quantities and amounts from the fixture. Prints JSON."""
import csv
import json
import sys
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

FIX = Path(__file__).resolve().parent.parent / "fixture"
HOLIDAYS = {date.fromisoformat(d) for d in
            ["2026-10-12", "2026-11-26", "2026-12-24", "2026-12-25", "2026-12-28", "2027-01-01", "2027-01-18"]}
LADDER = [(300000, "facilities_manager"), (1200000, "finance_director"), (3000000, "coo")]

MOVE = date(2027, 1, 16)            # email 2026-10-02 replaces kickoff 2026-12-12
TERM_END = date(2027, 2, 28)
ACCESS = date(2026, 10, 26)


def wd(d):
    return d.weekday() < 5 and d not in HOLIDAYS


def prev_wd(d):
    while not wd(d):
        d -= timedelta(days=1)
    return d


def add_wd(d, n):
    step = 1 if n > 0 else -1
    k = 0
    while k < abs(n):
        d += timedelta(days=step)
        if wd(d):
            k += 1
    return d


def next_weekday(d, weekday):
    d += timedelta(days=1)
    while d.weekday() != weekday:
        d += timedelta(days=1)
    return d


def month_end(d):
    nxt = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return nxt - timedelta(days=1)


def money(qty, price, tier_qty, pct, min_qty, need):
    q = max(need, min_qty)
    unit = Decimal(price)
    if tier_qty and q >= tier_qty:
        unit = unit * (Decimal(100) - Decimal(pct)) / Decimal(100)
    unit = int(unit.quantize(Decimal(1), rounding=ROUND_HALF_UP))
    return q, unit, q * unit


def approver(amount):
    for limit, role in LADDER:
        if amount <= limit:
            return role
    return "board"


def staff():
    with open(FIX / "staff.csv") as f:
        return list(csv.DictReader(f))


def main():
    rows = staff()
    byname = {r["name"]: r for r in rows}
    sid = lambda n: byname[n]["staff_id"]
    deputy = lambda n: byname[n]["deputy_id"]

    def on_leave(name, d):
        r = byname[name]
        return bool(r["leave_from"]) and r["leave_from"] <= d.isoformat() <= r["leave_to"]

    def owner(name, due):
        return deputy(name) if on_leave(name, due) else sid(name)

    seated = {}
    for r in rows:
        if (r["start_date"] <= MOVE.isoformat() and (not r["end_date"] or r["end_date"] > MOVE.isoformat())
                and r["location"] in ("office", "hybrid")):
            seated[r["team"]] = seated.get(r["team"], 0) + 1
    n = sum(seated.values())

    notice_deadline = prev_wd(TERM_END - timedelta(days=120))
    dilaps_deadline = prev_wd(TERM_END - timedelta(days=28))
    notice_due = add_wd(notice_deadline, -5)
    firestop_due = add_wd(ACCESS, 4)
    cabling_due = prev_wd(MOVE - timedelta(weeks=4))
    furn_due = prev_wd(MOVE - timedelta(weeks=2))
    lift_due = add_wd(MOVE, -15)
    comms_due = next_weekday(next_weekday(date(2026, 10, 13), 4), 4)
    comms_due = next_weekday(date(2026, 10, 13), 4) + timedelta(days=7)
    signoff_due = add_wd(date(2026, 10, 6), 10)
    passes_due = add_wd(MOVE, -10)
    mover_due = prev_wd(month_end(date(2026, 10, 13)))
    seat_due = prev_wd(MOVE - timedelta(weeks=3))
    pack_due = MOVE - timedelta(days=1)
    av_due = prev_wd(MOVE - timedelta(weeks=1))
    order_due = add_wd(signoff_due, 1)

    tasks = {
        "LEASE_SURRENDER_NOTICE": (owner("Tobias Hale", notice_due), notice_due, notice_due),
        "FIRESTOP_INSPECTION": (owner("Rafael Dunmore", firestop_due), ACCESS, firestop_due),
        "CABLING_INSTALL": (owner("Dev Anand", cabling_due), cabling_due, cabling_due),
        "AV_INSTALL": (owner("Mei-Lin Okoro", av_due), av_due, av_due),
        "FURNITURE_ORDER": (owner("Rafael Dunmore", order_due), order_due, order_due),
        "FURNITURE_DELIVERY": (owner("Rafael Dunmore", furn_due), furn_due, furn_due),
        "MOVER_BOOKING": (owner("Rafael Dunmore", mover_due), mover_due, mover_due),
        "LIFT_BOOKING": (owner("Rafael Dunmore", lift_due), lift_due, lift_due),
        "SEAT_PLAN_PUBLISH": (owner("Sunita Vance", seat_due), seat_due, seat_due),
        "STAFF_COMMS": (owner("Sunita Vance", comms_due), comms_due, comms_due),
        "SECURITY_PASSES": (owner("Priya Nair", passes_due), passes_due, passes_due),
        "PACK_DAY": (owner("Imogen Fraser", pack_due), pack_due, pack_due),
        "MOVE_EXECUTION": (owner("Imogen Fraser", MOVE), MOVE, MOVE),
        "DILAPIDATIONS_WORKS": (owner("Rafael Dunmore", dilaps_deadline), dilaps_deadline, dilaps_deadline),
        "KEY_HANDBACK": (owner("Tobias Hale", prev_wd(TERM_END)), prev_wd(TERM_END), prev_wd(TERM_END)),
        "BUDGET_SIGNOFF": (owner("Ines Calloway", signoff_due), signoff_due, signoff_due),
    }
    deps = {
        "LEASE_SURRENDER_NOTICE": [], "FIRESTOP_INSPECTION": [], "LIFT_BOOKING": [], "SEAT_PLAN_PUBLISH": [],
        "STAFF_COMMS": [], "PACK_DAY": [], "BUDGET_SIGNOFF": [],
        "CABLING_INSTALL": ["FIRESTOP_INSPECTION"],
        "AV_INSTALL": ["FIRESTOP_INSPECTION", "FURNITURE_DELIVERY"],
        "FURNITURE_DELIVERY": ["CABLING_INSTALL", "FURNITURE_ORDER"],
        "FURNITURE_ORDER": ["BUDGET_SIGNOFF"], "MOVER_BOOKING": ["BUDGET_SIGNOFF"],
        "SECURITY_PASSES": ["SEAT_PLAN_PUBLISH"],
        "MOVE_EXECUTION": ["MOVER_BOOKING", "LIFT_BOOKING", "PACK_DAY", "AV_INSTALL"],
        "DILAPIDATIONS_WORKS": ["MOVE_EXECUTION"], "KEY_HANDBACK": ["DILAPIDATIONS_WORKS"],
    }

    cat = {}
    with open(FIX / "quote-furniture.csv") as f:
        for r in csv.DictReader(f):
            cat[r["item_code"]] = r

    def fur(code, need):
        r = cat[code]
        return money(need, int(r["unit_price_minor"]), int(r["tier_qty"] or 0), int(r["tier_pct_off"] or 0),
                     int(r["min_order_qty"]), need)

    lines = {}
    spare = 3
    lines[("Orrin Office Supply", "DSK-SIT-140")] = fur("DSK-SIT-140", n + spare)
    lines[("Orrin Office Supply", "CHR-MESH-150")] = fur("CHR-MESH-150", n + spare)
    lines[("Orrin Office Supply", "MTG-CHR-STK")] = fur("MTG-CHR-STK", 30)
    lines[("Orrin Office Supply", "LKR-4")] = fur("LKR-4", 10)
    lines[("Lumen Cable & AV", "CAB-DROP-C6")] = money(0, 9400, 100, 10, 60, n + spare + 10)
    lines[("Lumen Cable & AV", "AV-PKG-B")] = money(0, 960000, 0, 0, 1, 1)
    lines[("Lumen Cable & AV", "AV-PKG-A")] = money(0, 310000, 0, 0, 1, 3)
    lines[("Fenwick Removals", "FRM-CRATE")] = money(0, 470, 150, 5, 120, 4 * n)
    lines[("Fenwick Removals", "FRM-IT-HANDLING")] = money(0, 2100, 0, 0, 20, n)
    lines[("Fenwick Removals", "FRM-SAT-MOVE")] = money(0, 315000, 0, 0, 1, 1)
    total = sum(v[2] for v in lines.values())

    out = {
        "seated": seated, "seated_total": n,
        "milestones": {"MOVE_DAY": MOVE.isoformat(), "SURRENDER_NOTICE_DEADLINE": notice_deadline.isoformat(),
                       "DILAPIDATIONS_DEADLINE": dilaps_deadline.isoformat()},
        "tasks": {k: {"owner": v[0], "start": v[1].isoformat(), "due": v[2].isoformat(), "deps": deps[k]}
                  for k, v in tasks.items()},
        "lines": {f"{v}|{c}": {"qty": q[0], "unit": q[1], "total": q[2], "approver": approver(q[2])}
                  for (v, c), q in lines.items()},
        "total": total, "total_approver": approver(total),
    }
    json.dump(out, sys.stdout, indent=1)


main()
