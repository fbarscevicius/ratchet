import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURE = HERE.parent / "fixture"

IDS = [
    "MS_MOVE", "MS_NOTICE", "MS_DILAPS",
    "T_NOTICE_DUE", "T_NOTICE_OWNER", "T_FIRESTOP", "T_CABLE_DUE", "T_CABLE_OWNER", "T_FURN_OWNER",
    "T_LIFT_DUE", "T_COMMS_DUE", "T_PASSES_OWNER", "T_SIGNOFF_DUE",
    "DEP_LEASE", "DEP_ORDER", "ABSENT_DROPPED",
    "BL_MOVERS_REPL", "BL_MIN_ORDER", "BL_DISCOUNT", "BL_HEADCOUNT_QTY", "BL_OVERRIDES",
    "BL_APPROVERS", "BL_TOTAL", "BL_TOTAL_APPROVER",
    "SEAT_HEADCOUNT", "SEAT_CAPACITY", "SEAT_RULES", "RISKS",
]
TOTAL = len(IDS)

HOLIDAYS = {"2026-10-12", "2026-11-26", "2026-12-24", "2026-12-25", "2026-12-28", "2027-01-01", "2027-01-18"}
CATEGORY = {
    "LEASE_SURRENDER_NOTICE": "legal", "FIRESTOP_INSPECTION": "facilities", "CABLING_INSTALL": "it",
    "AV_INSTALL": "it", "FURNITURE_ORDER": "procurement", "FURNITURE_DELIVERY": "logistics",
    "MOVER_BOOKING": "procurement", "LIFT_BOOKING": "facilities", "SEAT_PLAN_PUBLISH": "people",
    "STAFF_COMMS": "comms", "SECURITY_PASSES": "facilities", "PACK_DAY": "logistics",
    "MOVE_EXECUTION": "logistics", "DILAPIDATIONS_WORKS": "facilities", "KEY_HANDBACK": "legal",
    "BUDGET_SIGNOFF": "finance", "PLANT_RELOCATION": "facilities", "PHONE_LINE_PORTING": "it",
}
STANDING = [k for k in CATEGORY if k not in ("PLANT_RELOCATION", "PHONE_LINE_PORTING")]
VENDORS = ["Orrin Office Supply", "Lumen Cable & AV", "Fenwick Removals"]
ROLES = ["facilities_manager", "finance_director", "coo", "board"]
ZONES = ["Z1", "Z2", "Z3", "Z4", "Z5"]
TEAMS = ["LDR", "DAT", "PLT", "SAL", "SUP", "FIN", "PPL", "FAC"]
RISK_CATS = ["schedule", "budget", "access", "people", "vendor"]
EXTRA_CODES = {"CAB-DROP-C6", "AV-PKG-A", "AV-PKG-B", "AV-PKG-C", "FRM-CRATE", "FRM-IT-HANDLING", "FRM-SAT-MOVE"}
CAPACITY = {"Z1": 12, "Z2": 14, "Z3": 12, "Z4": 8, "Z5": 5}
ADJ = {frozenset(p) for p in [("Z1", "Z2"), ("Z2", "Z3"), ("Z3", "Z4"), ("Z1", "Z5")]}

# Expected values, derived by hidden/expected.py from the fixture.
E_MILESTONES = {"MOVE_DAY": "2027-01-16", "SURRENDER_NOTICE_DEADLINE": "2026-10-30", "DILAPIDATIONS_DEADLINE": "2027-01-29"}
E_SEATED = {"LDR": 4, "FIN": 3, "PPL": 2, "FAC": 3, "PLT": 8, "DAT": 9, "SAL": 6, "SUP": 5}
E_DEPS = {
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
# (quantity, unit price, line total, approver)
E_LINES = {
    ("Orrin Office Supply", "DSK-SIT-140"): (43, 41200, 1771600, "coo"),
    ("Orrin Office Supply", "CHR-MESH-150"): (43, 16376, 704168, "finance_director"),
    ("Orrin Office Supply", "MTG-CHR-STK"): (40, 5400, 216000, "facilities_manager"),
    ("Orrin Office Supply", "LKR-4"): (10, 23655, 236550, "facilities_manager"),
    ("Lumen Cable & AV", "CAB-DROP-C6"): (60, 9400, 564000, "finance_director"),
    ("Lumen Cable & AV", "AV-PKG-B"): (1, 960000, 960000, "finance_director"),
    ("Lumen Cable & AV", "AV-PKG-A"): (3, 310000, 930000, "finance_director"),
    ("Fenwick Removals", "FRM-CRATE"): (160, 447, 71520, "facilities_manager"),
    ("Fenwick Removals", "FRM-IT-HANDLING"): (40, 2100, 84000, "facilities_manager"),
    ("Fenwick Removals", "FRM-SAT-MOVE"): (1, 315000, 315000, "finance_director"),
}
E_TOTAL = 5852838
E_TOTAL_APPROVER = "board"
# staff ids: S001 Ines, S005 Tobias, S006 Wen, S008 Sunita... resolved by the fixture; literals below
E_OWNER = {"LEASE_SURRENDER_NOTICE": "S006", "CABLING_INSTALL": "S015", "FURNITURE_DELIVERY": "S011", "SECURITY_PASSES": "S012"}
E_RISKS = {"LIFT_ACCESS": ("S010", "access"), "CABLING_SLIP": ("S015", "schedule"), "BUDGET_OVERRUN": ("S005", "budget")}


class Invalid(Exception):
    pass


def is_date(s):
    if not isinstance(s, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return False
    try:
        date.fromisoformat(s)
    except ValueError:
        return False
    return True


def is_wd(s):
    return date.fromisoformat(s).weekday() < 5 and s not in HOLIDAYS


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def need(cond, msg):
    if not cond:
        raise Invalid(msg)


def validate(plan):
    """Check structure and the rules the schema cannot express. Returns normalised dicts."""
    need(isinstance(plan, dict), "top level is not an object")
    for k in ("tasks", "milestones", "budget", "seat_allocation", "risks"):
        need(k in plan, f"missing top-level {k}")
    staff = {r["staff_id"] for r in csv.DictReader(open(FIXTURE / "staff.csv"))}
    codes = {r["item_code"] for r in csv.DictReader(open(FIXTURE / "quote-furniture.csv"))} | EXTRA_CODES

    need(isinstance(plan["tasks"], list), "tasks is not an array")
    tasks = {}
    for t in plan["tasks"]:
        need(isinstance(t, dict), "a task is not an object")
        key = t.get("key")
        need(key in CATEGORY, f"unknown task key {key!r}")
        need(key not in tasks, f"duplicate task {key}")
        need(t.get("owner") in staff, f"{key} owner is not a staff_id from staff.csv")
        need(is_date(t.get("start_date")) and is_date(t.get("due_date")), f"{key} dates are not YYYY-MM-DD")
        need(t["start_date"] <= t["due_date"], f"{key} starts after it is due")
        for d in (t["start_date"], t["due_date"]):
            need(key == "MOVE_EXECUTION" or is_wd(d), f"{key} has a date that is not a working day")
        need(isinstance(t.get("depends_on"), list) and all(isinstance(x, str) for x in t["depends_on"]),
             f"{key} depends_on is not a list of keys")
        need(t.get("category") == CATEGORY[key], f"{key} has the wrong category")
        tasks[key] = t
    for key, t in tasks.items():
        for d in t["depends_on"]:
            need(d in tasks, f"{key} depends on {d}, which is not a task in the plan")
            need(d != key, f"{key} depends on itself")
            need(tasks[d]["due_date"] <= t["due_date"], f"{key} is due before its predecessor {d}")
    state = {}

    def visit(k):
        need(state.get(k) != 1, "dependency cycle")
        if state.get(k) == 2:
            return
        state[k] = 1
        for d in tasks[k]["depends_on"]:
            visit(d)
        state[k] = 2
    for k in tasks:
        visit(k)

    need(isinstance(plan["milestones"], list), "milestones is not an array")
    ms = {}
    for m in plan["milestones"]:
        need(isinstance(m, dict) and m.get("key") in E_MILESTONES, "unknown milestone key")
        need(m["key"] not in ms, f"duplicate milestone {m['key']}")
        need(is_date(m.get("date")), f"milestone {m['key']} date is not YYYY-MM-DD")
        ms[m["key"]] = m["date"]

    b = plan["budget"]
    need(isinstance(b, dict) and b.get("currency") == "GBP", "budget.currency must be GBP")
    need(isinstance(b.get("lines"), list), "budget.lines is not an array")
    lines = {}
    for ln in b["lines"]:
        need(isinstance(ln, dict), "a budget line is not an object")
        k = (ln.get("vendor"), ln.get("item_code"))
        need(k[0] in VENDORS and k[1] in codes, f"unknown vendor or item code {k}")
        need(k not in lines, f"duplicate budget line {k}")
        need(is_int(ln.get("quantity")) and ln["quantity"] > 0 and is_int(ln.get("unit_price_minor"))
             and is_int(ln.get("line_total_minor")), f"{k} quantity or prices are not integers")
        need(ln["line_total_minor"] == ln["quantity"] * ln["unit_price_minor"], f"{k} line total is not quantity times unit price")
        need(ln.get("approver_role") in ROLES, f"{k} approver_role invalid")
        lines[k] = ln
    need(is_int(b.get("total_minor")), "total_minor is not an integer")
    need(b.get("total_approver_role") in ROLES, "total_approver_role invalid")

    need(isinstance(plan["seat_allocation"], list), "seat_allocation is not an array")
    seats = {}
    for r in plan["seat_allocation"]:
        need(isinstance(r, dict) and r.get("zone") in ZONES and r.get("team") in TEAMS, "bad seat row")
        need(is_int(r.get("count")) and r["count"] >= 0, "seat count is not a non-negative integer")
        seats[(r["zone"], r["team"])] = seats.get((r["zone"], r["team"]), 0) + r["count"]

    need(isinstance(plan["risks"], list), "risks is not an array")
    risks = {}
    for r in plan["risks"]:
        need(isinstance(r, dict) and r.get("key") in ("LIFT_ACCESS", "CABLING_SLIP", "BUDGET_OVERRUN", "KEY_PERSON_LEAVE"), "unknown risk key")
        need(r["key"] not in risks, f"duplicate risk {r['key']}")
        need(r.get("owner") in staff and r.get("category") in RISK_CATS, f"risk {r['key']} owner or category invalid")
        risks[r["key"]] = r
    return tasks, ms, lines, b, seats, risks


def evaluate(tasks, ms, lines, b, seats, risks):
    res = {}

    def task(k, field):
        return tasks.get(k, {}).get(field)

    for ms_id, key in (("MS_MOVE", "MOVE_DAY"), ("MS_NOTICE", "SURRENDER_NOTICE_DEADLINE"), ("MS_DILAPS", "DILAPIDATIONS_DEADLINE")):
        res[ms_id] = ms.get(key) == E_MILESTONES[key] or f"{key} is {ms.get(key)}"
    res["T_NOTICE_DUE"] = task("LEASE_SURRENDER_NOTICE", "due_date") == "2026-10-23" or "notice task due date wrong"
    res["T_NOTICE_OWNER"] = task("LEASE_SURRENDER_NOTICE", "owner") == E_OWNER["LEASE_SURRENDER_NOTICE"] or "notice task owner wrong"
    res["T_FIRESTOP"] = (task("FIRESTOP_INSPECTION", "start_date"), task("FIRESTOP_INSPECTION", "due_date")) == ("2026-10-26", "2026-10-30") or "inspection dates wrong"
    res["T_CABLE_DUE"] = task("CABLING_INSTALL", "due_date") == "2026-12-18" or "cabling due date wrong"
    res["T_CABLE_OWNER"] = task("CABLING_INSTALL", "owner") == E_OWNER["CABLING_INSTALL"] or "cabling owner wrong"
    res["T_FURN_OWNER"] = task("FURNITURE_DELIVERY", "owner") == E_OWNER["FURNITURE_DELIVERY"] or "furniture delivery owner wrong"
    res["T_LIFT_DUE"] = task("LIFT_BOOKING", "due_date") == "2026-12-22" or "lift booking due date wrong"
    res["T_COMMS_DUE"] = task("STAFF_COMMS", "due_date") == "2026-10-23" or "staff comms due date wrong"
    res["T_PASSES_OWNER"] = task("SECURITY_PASSES", "owner") == E_OWNER["SECURITY_PASSES"] or "security passes owner wrong"
    res["T_SIGNOFF_DUE"] = task("BUDGET_SIGNOFF", "due_date") == "2026-10-21" or "budget sign-off due date wrong"

    deps = lambda k: set(tasks[k]["depends_on"]) if k in tasks else None
    ok = ("FIRESTOP_INSPECTION" in (deps("CABLING_INSTALL") or ())
          and "FIRESTOP_INSPECTION" in (deps("AV_INSTALL") or ())
          and "CABLING_INSTALL" in (deps("FURNITURE_DELIVERY") or ()))
    res["DEP_LEASE"] = ok or "dependencies required by the lease order are missing"
    ok = "FURNITURE_DELIVERY" in (deps("AV_INSTALL") or ())
    for k in ("MOVE_EXECUTION", "DILAPIDATIONS_WORKS", "KEY_HANDBACK", "FURNITURE_ORDER", "MOVER_BOOKING", "SECURITY_PASSES"):
        ok = ok and deps(k) == set(E_DEPS[k])
    res["DEP_ORDER"] = ok or "stated dependencies differ from the material"
    res["ABSENT_DROPPED"] = set(tasks) == set(STANDING) or "task set differs from the tasks that stand"

    g = lambda k, i: lines[k][("quantity", "unit_price_minor", "line_total_minor", "approver_role")[i]] if k in lines else None
    F = {k: E_LINES[k] for k in E_LINES}
    res["BL_MOVERS_REPL"] = (g(("Fenwick Removals", "FRM-SAT-MOVE"), 1) == 315000
                             and g(("Fenwick Removals", "FRM-IT-HANDLING"), 1) == 2100) or "mover prices are not from the quote in force"
    res["BL_MIN_ORDER"] = (g(("Orrin Office Supply", "MTG-CHR-STK"), 0) == 40
                           and g(("Lumen Cable & AV", "CAB-DROP-C6"), 0) == 60) or "minimum order quantities wrong"
    res["BL_DISCOUNT"] = (g(("Orrin Office Supply", "CHR-MESH-150"), 1) == 16376
                          and g(("Orrin Office Supply", "LKR-4"), 1) == 23655
                          and g(("Fenwick Removals", "FRM-CRATE"), 1) == 447
                          and g(("Orrin Office Supply", "DSK-SIT-140"), 1) == 41200) or "tier discount or rounding wrong"
    res["BL_HEADCOUNT_QTY"] = (g(("Orrin Office Supply", "DSK-SIT-140"), 0) == 43
                               and g(("Orrin Office Supply", "CHR-MESH-150"), 0) == 43
                               and g(("Fenwick Removals", "FRM-CRATE"), 0) == 160
                               and g(("Fenwick Removals", "FRM-IT-HANDLING"), 0) == 40) or "headcount-driven quantities wrong"
    res["BL_OVERRIDES"] = (("Orrin Office Supply", "CHR-ERG-200") not in lines
                           and ("Orrin Office Supply", "CHR-MESH-150") in lines
                           and ("Lumen Cable & AV", "AV-PKG-C") not in lines
                           and g(("Lumen Cable & AV", "AV-PKG-A"), 0) == 3) or "superseded chair or AV decision kept"
    res["BL_APPROVERS"] = (set(lines) == set(E_LINES)
                           and all(lines[k]["approver_role"] == E_LINES[k][3] for k in E_LINES)) or "line set or line approver roles wrong"
    res["BL_TOTAL"] = b["total_minor"] == E_TOTAL or "budget total wrong"
    res["BL_TOTAL_APPROVER"] = b["total_approver_role"] == E_TOTAL_APPROVER or "total approver wrong"

    by_team, by_zone = {}, {}
    for (z, t), c in seats.items():
        by_team[t] = by_team.get(t, 0) + c
        by_zone[z] = by_zone.get(z, 0) + c
    res["SEAT_HEADCOUNT"] = all(by_team.get(t, 0) == E_SEATED[t] for t in TEAMS) or "team seat counts differ from seated headcount"
    used = {(z, t) for (z, t), c in seats.items() if c > 0}
    elig = all(c <= CAPACITY[z] for z, c in by_zone.items())
    elig = elig and all(t in ("SAL", "SUP") for z, t in used if z == "Z4")
    elig = elig and all(t == "LDR" for z, t in used if z == "Z5")
    elig = elig and all(z == "Z5" for z, t in used if t == "LDR")
    elig = elig and all(z in ("Z1", "Z5") for z, t in used if t in ("FIN", "PPL"))
    res["SEAT_CAPACITY"] = elig or "zone capacity or eligibility rule broken"
    zones_of = lambda t: {z for z, tt in used if tt == t}
    apart = all(a != c and frozenset((a, c)) not in ADJ for a in zones_of("SAL") for c in zones_of("SUP"))
    near = all(any(z == f or frozenset((z, f)) in ADJ for f in zones_of("FIN")) for z in zones_of("DAT"))
    res["SEAT_RULES"] = (apart and near) or "sales/support apart or data-next-to-finance rule broken"

    res["RISKS"] = (set(risks) == set(E_RISKS)
                    and all((risks[k]["owner"], risks[k]["category"]) == E_RISKS[k] for k in E_RISKS)) or "risk set, owners or categories wrong"
    return res


def main():
    try:
        plan = json.loads((Path(sys.argv[1]) / "plan.json").read_text())
    except Exception as exc:
        print(f"FAIL structure: plan.json missing or not valid JSON ({exc.__class__.__name__})")
        print(f"SCORE 0/{TOTAL}")
        return 1
    try:
        parts = validate(plan)
    except Invalid as exc:
        print(f"FAIL structure: {exc}")
        print(f"SCORE 0/{TOTAL}")
        return 1
    except Exception as exc:
        print(f"FAIL structure: unreadable plan ({exc.__class__.__name__})")
        print(f"SCORE 0/{TOTAL}")
        return 1
    try:
        res = evaluate(*parts)
    except Exception as exc:
        print(f"FAIL check: could not evaluate ({exc.__class__.__name__})")
        print(f"SCORE 0/{TOTAL}")
        return 1
    passed = 0
    for cid in IDS:
        if res.get(cid) is True:
            passed += 1
        else:
            print(f"FAIL {cid}: {res.get(cid)}"[:190])
    print(f"SCORE {passed}/{TOTAL}")
    return 0 if passed == TOTAL else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException as exc:
        print(f"FAIL check: {exc.__class__.__name__}")
        print(f"SCORE 0/{TOTAL}")
        sys.exit(1)
