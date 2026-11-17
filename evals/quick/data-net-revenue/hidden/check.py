"""Check answer.json against the expected values."""
import json
import sys
from pathlib import Path

EXPECTED = {
 "2024-01": 65668.19,
 "2024-02": 63279.8,
 "2024-03": 49602.83,
 "2024-04": 60379.0,
 "2024-05": 54014.22,
 "2024-06": 54075.82,
 "2024-07": -3081.79,
 "2024-08": -368.0
}
CARELESS = {
 "duplicate order rows counted twice": {
  "2024-01": 68156.29,
  "2024-02": 65094.19,
  "2024-03": 51279.88,
  "2024-04": 61275.8,
  "2024-05": 55300.35,
  "2024-06": 56160.43,
  "2024-07": -3081.79,
  "2024-08": -368.0
 },
 "slash-format dates dropped": {
  "2024-01": 50783.99,
  "2024-02": 46259.88,
  "2024-03": 36651.03,
  "2024-04": 45352.31,
  "2024-05": 42302.15,
  "2024-06": 43250.67,
  "2024-07": -2601.15,
  "2024-08": -140.01
 },
 "refund booked in the order month": {
  "2024-01": 61721.47,
  "2024-02": 63362.51,
  "2024-03": 50272.99,
  "2024-04": 60995.8,
  "2024-05": 53240.56,
  "2024-06": 53976.74
 },
 "cancelled orders included": {
  "2024-01": 70786.39,
  "2024-02": 69217.09,
  "2024-03": 56308.41,
  "2024-04": 64536.09,
  "2024-05": 58509.76,
  "2024-06": 59609.96,
  "2024-07": -3081.79,
  "2024-08": -368.0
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
