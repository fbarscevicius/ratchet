"""Check answer.json against the expected values."""
import json
import sys
from pathlib import Path

EXPECTED = {
 "2024-01": 50.77,
 "2024-02": 39.17,
 "2024-03": 55.56,
 "2024-04": 39.02,
 "2024-05": 44.0,
 "2024-06": 56.91
}
CARELESS = {
 "both signup rows counted as separate members": {
  "2024-01": 50.77,
  "2024-02": 39.34,
  "2024-03": 55.56,
  "2024-04": 38.52,
  "2024-05": 43.18,
  "2024-06": 56.25
 },
 "latest signup used instead of earliest": {
  "2024-01": 49.19,
  "2024-02": 39.82,
  "2024-03": 54.4,
  "2024-04": 38.4,
  "2024-05": 44.19,
  "2024-06": 54.92
 },
 "first instant of month after the following one counted": {
  "2024-01": 53.08,
  "2024-02": 41.67,
  "2024-03": 57.94,
  "2024-04": 41.46,
  "2024-05": 46.4,
  "2024-06": 56.91
 },
 "event at 00:00:00 on the first of the following month missed": {
  "2024-01": 48.46,
  "2024-02": 36.67,
  "2024-03": 53.17,
  "2024-04": 36.59,
  "2024-05": 41.6,
  "2024-06": 54.47
 },
 "cohort without following-month data reported as 0": {
  "2024-01": 50.77,
  "2024-02": 39.17,
  "2024-03": 55.56,
  "2024-04": 39.02,
  "2024-05": 44.0,
  "2024-06": 56.91,
  "2024-07": 0.0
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
