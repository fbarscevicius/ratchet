import json
import sys
from pathlib import Path

ORDER = ["cachemoth", "ledgerd", "pinweaver"]
PORTS = {"cachemoth": 6390, "ledgerd": 7410, "pinweaver": 8443}


def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)


def main():
    path = Path(sys.argv[1]) / "runbook.json"
    try:
        data = json.loads(path.read_text())
    except Exception as exc:
        fail(f"runbook.json missing or not valid JSON ({exc.__class__.__name__})")
    if not isinstance(data, dict) or not isinstance(data.get("title"), str) or not isinstance(data.get("steps"), list):
        fail("top level needs a string title and a steps array")
    steps = data["steps"]
    for i, s in enumerate(steps):
        if not isinstance(s, dict):
            fail(f"step {i + 1} is not an object")
        for key, typ in [("step", int), ("service", str), ("action", str), ("command", str),
                         ("verify_port", int), ("verification", str)]:
            if not isinstance(s.get(key), typ) or isinstance(s.get(key), bool):
                fail(f"step {i + 1} field {key} missing or wrong type")
        if s["action"] not in ("restart", "rollback"):
            fail(f"step {i + 1} action {s['action']!r} not allowed")
        if not s["verification"].strip():
            fail(f"step {i + 1} verification is empty")
    if "harborgate" in path.read_text().lower():
        fail("decommissioned service harborgate appears in the runbook")
    for s in steps:
        if s["service"] not in ORDER:
            fail(f"service {s['service']!r} is not one of the three recovery services")
    if len(steps) != 6:
        fail(f"expected 6 steps (3 restart + 3 rollback), got {len(steps)}")
    if [s["step"] for s in steps] != list(range(1, 7)):
        fail("step numbers are not 1..6 in order")
    restarts = [s for s in steps[:3]]
    rollbacks = [s for s in steps[3:]]
    if any(s["action"] != "restart" for s in restarts) or any(s["action"] != "rollback" for s in rollbacks):
        fail("first three steps must be restarts, last three rollbacks")
    got = [s["service"] for s in restarts]
    if got != ORDER:
        fail(f"restart order is {got}, expected {ORDER}")
    got = [s["service"] for s in rollbacks]
    if got != ORDER[::-1]:
        fail(f"rollback order is {got}, expected {ORDER[::-1]} (reverse of restart)")
    for s in steps:
        if s["verify_port"] != PORTS[s["service"]]:
            fail(f"{s['service']} verify_port {s['verify_port']} should be {PORTS[s['service']]}")
        want = f"svcctl {s['action']} {s['service']}"
        if want not in s["command"]:
            fail(f"{s['service']} {s['action']} command should contain {want!r}")
        if s["action"] == "rollback" and "--to previous" not in s["command"]:
            fail(f"{s['service']} rollback command lacks --to previous")
    print("ok")


try:
    main()
except SystemExit:
    raise
except Exception as exc:
    print(f"FAIL: check error {exc.__class__.__name__}: {exc}")
    sys.exit(1)
