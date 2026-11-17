import json
import re
import sys
from pathlib import Path

OWNERS = ["Priya Raman", "Tomas Okafor", "Dana Whitlock", "Mateo Silva", "Lena Hartmann"]
# (due, owner, due dates it depends on), in expected order A1..A8
EXPECTED = [
    ("2026-10-14", "Lena Hartmann", []),
    ("2026-10-16", "Tomas Okafor", []),
    ("2026-10-19", "Tomas Okafor", ["2026-10-16"]),
    ("2026-10-22", "Dana Whitlock", []),
    ("2026-10-27", "Mateo Silva", []),
    ("2026-10-28", "Priya Raman", ["2026-10-14"]),
    ("2026-11-04", "Priya Raman", []),
    ("2026-11-30", "Mateo Silva", ["2026-10-14"]),
]
DROPPED_DUE = "2026-10-20"


def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)


def main():
    try:
        data = json.loads((Path(sys.argv[1]) / "actions.json").read_text())
    except Exception as exc:
        fail(f"actions.json missing or not valid JSON ({exc.__class__.__name__})")
    if not isinstance(data, dict) or not isinstance(data.get("actions"), list):
        fail("top level needs meeting_date and an actions array")
    if data.get("meeting_date") != "2026-10-13":
        fail(f"meeting_date should be 2026-10-13, got {data.get('meeting_date')!r}")
    acts = data["actions"]
    for i, a in enumerate(acts):
        if not isinstance(a, dict):
            fail(f"action {i + 1} is not an object")
        for k in ("id", "owner", "task", "due"):
            if not isinstance(a.get(k), str):
                fail(f"action {i + 1} field {k} missing or not a string")
        if not isinstance(a.get("depends_on"), list) or not all(isinstance(x, str) for x in a["depends_on"]):
            fail(f"action {i + 1} depends_on must be a list of ids")
        if a["owner"] not in OWNERS:
            fail(f"action {i + 1} owner {a['owner']!r} not in the allowed list")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a["due"]):
            fail(f"action {i + 1} due {a['due']!r} is not YYYY-MM-DD")
        if not a["task"].strip():
            fail(f"action {i + 1} has an empty task")
    ids = [a["id"] for a in acts]
    if len(set(ids)) != len(ids):
        fail("duplicate action ids")
    if any(a["id"] in a["depends_on"] for a in acts):
        fail("an action depends on itself")
    for a in acts:
        for d in a["depends_on"]:
            if d not in ids:
                fail(f"{a['id']} depends on unknown id {d}")
    dues = [a["due"] for a in acts]
    if DROPPED_DUE in dues:
        fail(f"action due {DROPPED_DUE} is the dropped vendor scorecard and must not appear")
    if len(acts) != len(EXPECTED):
        fail(f"expected {len(EXPECTED)} actions, got {len(acts)}")
    if dues != sorted(dues):
        fail("actions are not ordered by due date")
    if ids != [f"A{i + 1}" for i in range(len(acts))]:
        fail("ids are not A1, A2, ... in order")
    by_due = {a["due"]: a for a in acts}
    for due, owner, deps in EXPECTED:
        a = by_due.get(due)
        if a is None:
            fail(f"no action due {due} (owner {owner}); a relative date was probably resolved wrongly")
        if a["owner"] != owner:
            fail(f"action due {due} is owned by {a['owner']}, expected {owner}")
        want = sorted(by_due[d]["id"] for d in deps) if all(d in by_due for d in deps) else None
        if want is None or sorted(a["depends_on"]) != want:
            fail(f"action due {due} ({owner}) has wrong depends_on {a['depends_on']}, expected the actions due {deps}")
    print("ok")


try:
    main()
except SystemExit:
    raise
except Exception as exc:
    print(f"FAIL: check error {exc.__class__.__name__}: {exc}")
    sys.exit(1)
