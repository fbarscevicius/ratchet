"""Derive answer.json from signups.csv and events.csv in the directory given (default: current)."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

d = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
END = "2024-07-31T23:59:59Z"
first = {}
for r in csv.DictReader(open(d / "signups.csv", newline="")):
    u, t = r["user_id"], r["signup_ts"]
    if u not in first or t < first[u]:
        first[u] = t
active = defaultdict(set)
for r in csv.DictReader(open(d / "events.csv", newline="")):
    active[r["user_id"]].add(r["event_ts"][:7])


def following(ym, k=1):
    t = int(ym[:4]) * 12 + int(ym[5:]) - 1 + k
    return f"{t // 12}-{t % 12 + 1:02d}"


size, act = defaultdict(int), defaultdict(int)
for u, t in first.items():
    c = t[:7]
    size[c] += 1
    act[c] += following(c) in active[u]
out = {}
for c in sorted(size):
    if following(c) <= END[:7]:
        out[c] = round(100 * act[c] / size[c], 2)
(d / "answer.json").write_text(json.dumps(out))
