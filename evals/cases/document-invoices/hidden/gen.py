"""Seeded generator for fixture/timesheet.csv. Run from the case directory."""
import csv
import random
from datetime import date, timedelta

random.seed(8140)
PEOPLE = ["Imogen Pryce", "Rafael Ontiveros", "Sunita Karve", "Callum Reddy", "Wen Zhao"]
CLIENTS = ["Alderbank Foods", "Brightwell Dental", "Corvane Logistics", "Dunmore Studio"]
START = date(2026, 10, 5)
HEAVY = {("Imogen Pryce", 0), ("Imogen Pryce", 2), ("Rafael Ontiveros", 1), ("Rafael Ontiveros", 3),
         ("Sunita Karve", 2), ("Callum Reddy", 0), ("Callum Reddy", 3), ("Wen Zhao", 1)}
rows = []
for p in PEOPLE:
    for w in range(4):
        heavy = (p, w) in HEAVY
        for d in range(5 + (1 if heavy and random.random() < 0.7 else 0)):
            if not heavy and random.random() < 0.18:
                continue
            day = START + timedelta(days=7 * w + d)
            total = random.choice([9, 9.5, 10, 8.75]) if heavy else random.choice([6, 7, 7.5, 8, 6.5])
            if d == 5:
                total = random.choice([4, 5, 3.5])
            if random.random() < 0.3:
                a = round(total * random.choice([0.4, 0.5, 0.6]) * 4) / 4
                parts = [a, total - a]
            else:
                parts = [total]
            for h in parts:
                if h <= 0:
                    continue
                if random.random() < 0.08:
                    rows.append([day, p, "INTERNAL", "training", h, "N"])
                else:
                    c = random.choice(CLIENTS)
                    rows.append([day, p, c, random.choice(["retainer", "build", "support"]), h, "N" if random.random() < 0.04 else "Y"])
rows.sort(key=lambda r: (r[0], random.random()))
late = [rows.pop(random.randrange(len(rows))) for _ in range(5)]
rows += late
rows.insert(0, [date(2026, 10, 2), "Imogen Pryce", "Alderbank Foods", "build", 8, "Y"])
rows.append([date(2026, 11, 3), "Wen Zhao", "Corvane Logistics", "support", 7.5, "Y"])
with open("fixture/timesheet.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date", "person", "client", "project", "hours", "billable"])
    for r in rows:
        w.writerow([r[0].isoformat(), r[1], r[2], r[3], r[4], r[5]])
print(len(rows))
