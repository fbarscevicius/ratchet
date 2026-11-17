"""Check answer.json against the expected values."""
import json
import sys
from pathlib import Path

EXPECTED = {
 "East": 44463.03,
 "North": 40594.71,
 "South": 35617.7,
 "West": 42319.69,
 "unknown": 22796.58
}
CARELESS = {
 "join fans out over order lines": {
  "East": 110600.71,
  "North": 102611.26,
  "South": 85228.65,
  "West": 105100.18,
  "unknown": 49266.2
 },
 "failed payments included": {
  "East": 58470.81,
  "North": 51908.49,
  "South": 45927.53,
  "West": 56328.47,
  "unknown": 29474.51
 },
 "customers without region dropped": {
  "East": 44463.03,
  "North": 40594.71,
  "South": 35617.7,
  "West": 42319.69
 }
}
TOL = 0.01


def close(got, want):
    if set(got) != set(want):
        return False
    return all(isinstance(got[k], (int, float)) and not isinstance(got[k], bool) and abs(got[k] - want[k]) <= TOL for k in want)


def main():
    path = Path(sys.argv[1]) / "answer.json"
    try:
        got = json.loads(path.read_text())
    except FileNotFoundError:
        print("FAIL answer.json is missing")
        return 1
    except (ValueError, OSError):
        print("FAIL answer.json is not valid JSON")
        return 1
    if not isinstance(got, dict):
        print("FAIL answer.json is not a JSON object")
        return 1
    if close(got, EXPECTED):
        print("PASS")
        return 0
    for name, wrong in CARELESS.items():
        if close(got, wrong):
            print("FAIL answer matches the careless result: " + name)
            return 1
    missing = sorted(set(EXPECTED) - set(got))
    extra = sorted(set(got) - set(EXPECTED))
    if missing or extra:
        print("FAIL keys differ, missing %s, unexpected %s" % (missing, extra))
        return 1
    for k in EXPECTED:
        v = got[k]
        if not isinstance(v, (int, float)) or isinstance(v, bool) or abs(v - EXPECTED[k]) > TOL:
            print("FAIL value wrong for key " + k)
            return 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
