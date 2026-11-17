import json
import sys
from decimal import Decimal
from pathlib import Path

# Produced by hidden/expected.py from the fixture.
EXPECTED = {
    'Alderbank Foods': ("15047.67", [
        ('work', 'Callum Reddy', '2026-10-05', '0', '3.75', '496.41'),
        ('work', 'Callum Reddy', '2026-10-26', '3.75', '0', '330.94'),
        ('work', 'Imogen Pryce', '2026-10-05', '18.5', '0', '2220.00'),
        ('work', 'Imogen Pryce', '2026-10-12', '9.5', '0', '1140.00'),
        ('work', 'Imogen Pryce', '2026-10-19', '12', '7.5', '3022.50'),
        ('work', 'Imogen Pryce', '2026-10-26', '4.25', '0', '552.50'),
        ('work', 'Rafael Ontiveros', '2026-10-05', '7.5', '0', '712.50'),
        ('work', 'Rafael Ontiveros', '2026-10-12', '12.75', '0', '1211.25'),
        ('work', 'Rafael Ontiveros', '2026-10-19', '9.5', '0', '902.50'),
        ('work', 'Sunita Karve', '2026-10-05', '3.25', '0', '316.88'),
        ('work', 'Sunita Karve', '2026-10-12', '3.5', '0', '341.25'),
        ('work', 'Sunita Karve', '2026-10-19', '21.5', '5.75', '2937.19'),
        ('work', 'Sunita Karve', '2026-10-26', '3.5', '0', '341.25'),
        ('work', 'Wen Zhao', '2026-10-26', '4.75', '0', '522.50'),
    ]),
    'Brightwell Dental': ("18000.00", [
        ('work', 'Callum Reddy', '2026-10-05', '12', '2.75', '1423.03'),
        ('work', 'Callum Reddy', '2026-10-12', '6', '0', '529.50'),
        ('work', 'Callum Reddy', '2026-10-26', '2.25', '1.25', '364.03'),
        ('work', 'Imogen Pryce', '2026-10-05', '0', '1.5', '270.00'),
        ('work', 'Imogen Pryce', '2026-10-12', '18', '0', '2160.00'),
        ('work', 'Imogen Pryce', '2026-10-19', '9', '4', '1950.00'),
        ('work', 'Imogen Pryce', '2026-10-26', '22', '0', '2860.00'),
        ('work', 'Rafael Ontiveros', '2026-10-05', '10.5', '0', '997.50'),
        ('work', 'Rafael Ontiveros', '2026-10-12', '3.75', '2.25', '676.88'),
        ('work', 'Rafael Ontiveros', '2026-10-19', '8', '0', '760.00'),
        ('work', 'Rafael Ontiveros', '2026-10-26', '14', '0', '1330.00'),
        ('work', 'Sunita Karve', '2026-10-05', '13', '0', '1267.50'),
        ('work', 'Sunita Karve', '2026-10-12', '13.5', '0', '1316.25'),
        ('work', 'Sunita Karve', '2026-10-19', '18.5', '2', '2096.25'),
        ('work', 'Sunita Karve', '2026-10-26', '10.5', '0', '1023.75'),
        ('work', 'Wen Zhao', '2026-10-12', '0', '4.5', '742.50'),
        ('work', 'Wen Zhao', '2026-10-19', '6.5', '0', '715.00'),
        ('work', 'Wen Zhao', '2026-10-26', '5.75', '0', '632.50'),
        ('cap_adjustment', None, None, '0', '0', '-3114.69'),
    ]),
    'Corvane Logistics': ("20555.58", [
        ('work', 'Callum Reddy', '2026-10-05', '9.5', '0', '838.38'),
        ('work', 'Callum Reddy', '2026-10-12', '6', '0', '529.50'),
        ('work', 'Callum Reddy', '2026-10-26', '19.5', '5.5', '2448.94'),
        ('work', 'Imogen Pryce', '2026-10-05', '19.5', '0', '2340.00'),
        ('work', 'Imogen Pryce', '2026-10-12', '2.5', '0', '300.00'),
        ('work', 'Imogen Pryce', '2026-10-19', '9', '0', '1170.00'),
        ('work', 'Rafael Ontiveros', '2026-10-12', '23.5', '9', '3515.00'),
        ('work', 'Rafael Ontiveros', '2026-10-19', '6.5', '0', '617.50'),
        ('work', 'Rafael Ontiveros', '2026-10-26', '26', '7.25', '3503.13'),
        ('work', 'Sunita Karve', '2026-10-05', '3.5', '0', '341.25'),
        ('work', 'Sunita Karve', '2026-10-12', '2.5', '0', '243.75'),
        ('work', 'Sunita Karve', '2026-10-19', '0', '1.5', '219.38'),
        ('work', 'Sunita Karve', '2026-10-26', '10.5', '0', '1023.75'),
        ('work', 'Wen Zhao', '2026-10-05', '7', '0', '770.00'),
        ('work', 'Wen Zhao', '2026-10-12', '11.5', '4.5', '2007.50'),
        ('work', 'Wen Zhao', '2026-10-26', '6.25', '0', '687.50'),
    ]),
    'Dunmore Studio': ("10204.57", [
        ('work', 'Callum Reddy', '2026-10-05', '9', '0', '794.25'),
        ('work', 'Callum Reddy', '2026-10-19', '7.5', '0', '661.88'),
        ('work', 'Callum Reddy', '2026-10-26', '8.75', '0', '772.19'),
        ('work', 'Imogen Pryce', '2026-10-05', '0', '2', '360.00'),
        ('work', 'Imogen Pryce', '2026-10-12', '3', '0', '360.00'),
        ('work', 'Imogen Pryce', '2026-10-26', '2.75', '0', '357.50'),
        ('work', 'Rafael Ontiveros', '2026-10-05', '15.25', '0', '1448.75'),
        ('work', 'Rafael Ontiveros', '2026-10-19', '3.5', '0', '332.50'),
        ('work', 'Sunita Karve', '2026-10-12', '13', '0', '1267.50'),
        ('work', 'Wen Zhao', '2026-10-05', '7.5', '0', '825.00'),
        ('work', 'Wen Zhao', '2026-10-19', '15', '0', '1650.00'),
        ('work', 'Wen Zhao', '2026-10-26', '12.5', '0', '1375.00'),
    ]),
}

CENT = Decimal("0.01")


def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)


def num(v, where):
    if isinstance(v, bool) or not isinstance(v, Decimal):
        fail(f"{where} must be a number")
    return v


def main():
    path = Path(sys.argv[1]) / "invoices.json"
    try:
        data = json.loads(path.read_text(), parse_float=Decimal, parse_int=Decimal)
    except Exception as exc:
        fail(f"invoices.json missing or not valid JSON ({exc.__class__.__name__})")
    if not isinstance(data, dict) or not isinstance(data.get("invoices"), list):
        fail("top level needs an invoices array")
    invs = data["invoices"]
    for inv in invs:
        if not isinstance(inv, dict) or not isinstance(inv.get("client"), str) or not isinstance(inv.get("lines"), list):
            fail("each invoice needs a string client and a lines array")
        num(inv.get("total"), f"{inv['client']} total")
        for ln in inv["lines"]:
            if not isinstance(ln, dict):
                fail(f"{inv['client']} has a line that is not an object")
            if ln.get("kind") not in ("work", "cap_adjustment"):
                fail(f"{inv['client']} line kind {ln.get('kind')!r} not allowed")
            for k in ("person", "week_start"):
                if k not in ln or not (ln[k] is None or isinstance(ln[k], str)):
                    fail(f"{inv['client']} line field {k} missing or wrong type")
            for k in ("regular_hours", "overtime_hours", "amount"):
                num(ln.get(k), f"{inv['client']} line {k}")
    names = [i["client"] for i in invs]
    if names != sorted(names):
        fail("invoices are not ordered by client name")
    for n in names:
        if n not in EXPECTED:
            fail(f"unexpected invoice for {n!r}")
    for n in EXPECTED:
        if n not in names:
            fail(f"missing invoice for {n}")
    if len(set(names)) != len(names):
        fail("more than one invoice for a client")
    for inv in invs:
        c = inv["client"]
        total, exp_lines = EXPECTED[c]
        for ln in inv["lines"]:
            if ln["amount"] != ln["amount"].quantize(CENT):
                fail(f"{c} has a line amount not rounded to cents")
        if inv["total"] != inv["total"].quantize(CENT):
            fail(f"{c} total is not rounded to cents")
        if sum(ln["amount"] for ln in inv["lines"]) != inv["total"]:
            fail(f"{c} total does not equal the sum of its lines")
        kinds = [ln["kind"] for ln in inv["lines"]]
        if "cap_adjustment" in kinds and kinds.index("cap_adjustment") != len(kinds) - 1:
            fail(f"{c} cap_adjustment line is not last")
        if inv["total"] != Decimal(total):
            hint = ""
            if c == "Brightwell Dental" and inv["total"] > Decimal(total):
                hint = " (monthly cap not applied)"
            fail(f"{c} total {inv['total']} should be {total}{hint}")
        got = [(ln["kind"], ln["person"], ln["week_start"], ln["regular_hours"], ln["overtime_hours"], ln["amount"]) for ln in inv["lines"]]
        want = [(k, p, w, Decimal(r), Decimal(o), Decimal(a)) for k, p, w, r, o, a in exp_lines]
        if len(got) != len(want):
            fail(f"{c} has {len(got)} lines, expected {len(want)}")
        for g, w in zip(got, want):
            if g != w:
                fail(f"{c} line for {w[1]} week {w[2]} should be reg {w[3]} ot {w[4]} amount {w[5]}, got reg {g[3]} ot {g[4]} amount {g[5]}")
    print("ok")


try:
    main()
except SystemExit:
    raise
except Exception as exc:
    print(f"FAIL: check error {exc.__class__.__name__}: {exc}")
    sys.exit(1)
