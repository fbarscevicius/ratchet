"""Generate the feeds of the data-seq-recycling case and the expected values its check uses.

Usage: python3 gen.py
Writes fixture/data, steps/2/data, steps/3/data (the textile feed in steps/3/data/textiles)
and hidden/expected.json, then prints the planted tickets.
"""
import calendar
import csv
import json
import random
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE = HERE.parent
SEED = 7
YEAR = 2026
TARGET_LOADS = 4
STREAMS = ["paper", "glass", "cans", "plastics"]

# id, name, region, opened_on, closed_on (as the register knows it from the end of May)
SITES = [
    ("S01", "Alder Street", "North", "2017-03-06", ""),
    ("S02", "Brook Lane", "North", "2017-03-06", ""),
    ("S03", "Castle Yard", "West", "2018-06-11", ""),
    ("S04", "Dene Road", "East", "2018-06-11", ""),
    ("S05", "Elm Park", "East", "2019-04-01", ""),
    ("S06", "Ferry Quay", "West", "2019-04-01", ""),
    ("S07", "Gorse Hill", "North", "2019-09-16", "2026-02-20"),
    ("S08", "Heath Corner", "West", "2020-05-04", ""),
    ("S09", "Ivy Bridge", "East", "2021-02-01", ""),
    ("S10", "Juniper Way", "North", "2021-10-04", ""),
    ("S11", "Kiln Lane", "East", "2022-07-18", "2026-05-28"),
    ("S12", "Larch Close", "West", "2026-03-02", ""),
    ("S13", "Mill Green", "East", "2026-02-09", "2026-05-22"),
    ("S14", "Nettle Row", "North", "2026-04-01", ""),
]
CLOSED_AFTER_APRIL = {"S11", "S13"}  # closures the April register does not know yet
DROPPED = {"S07": 3, "S11": 6, "S13": 6}  # site -> first month whose feed omits its history

# Contamination rate (percent) per site for April to June; None marks a planted site-month.
RATES = {
    4: {"S01": 2.4, "S02": 5.3, "S03": None, "S04": 4.4, "S05": 2.8, "S06": 6.1, "S08": None,
        "S09": 5.7, "S10": 3.6, "S11": 4.9, "S12": 8.3, "S13": 6.6, "S14": 7.2},
    5: {"S01": 3.3, "S02": 4.6, "S03": 2.6, "S04": 5.1, "S05": 3.8, "S06": 6.4, "S08": 2.2,
        "S09": 7.0, "S10": 4.2, "S11": 5.5, "S12": 8.6, "S13": 5.9, "S14": 6.8},
    6: {"S01": None, "S02": 5.6, "S03": 3.4, "S04": None, "S05": 5.0, "S06": 5.3, "S08": None,
        "S09": 6.9, "S10": 6.3, "S12": 8.8, "S14": None},
}
# (month, site) -> exact totals: (loads, net kg, rejected kg)
EXACT = {
    (4, "S03"): (4, 6400, 200), (4, "S08"): (6, 9600, 300),          # exact tie, S08 heavier
    (6, "S01"): (4, 6400, 300), (6, "S14"): (6, 9600, 450),          # exact tie, S14 heavier
    (6, "S04"): (5, 7500, 312), (6, "S08"): (6, 9500, 403),          # 4.16 and 4.24: not a tie
}
# (month, site) -> fixed collection days
DAYS = {
    (4, "S09"): [2, 7, 12], (5, "S09"): [1, 5],                      # silent feed, April and May
    (6, "S05"): [4, 11, 18], (6, "S10"): [3, 9],                     # silent in June (10 days)
    (6, "S06"): [8, 15, 23],                                         # quiet tail, not silent
    (4, "S06"): [3, 14, 27], (4, "S13"): [6, 13, 25], (5, "S10"): [9, 17, 28],
}
LOAD_COUNT = {(4, "S12"): 5, (6, "S12"): 6, (6, "S03"): 5}
LAST_DAY = {(5, "S11"): 26, (5, "S13"): 21}
REISSUE = {(4, "S12"): 1, (6, "S12"): 2}  # (month, site) -> index of the load whose ticket was reissued
TWIN = (6, "S03")  # two separate loads with the same day, stream and weights

NOTICES = [  # id, site, raised_on, closed_on, text
    ("N-01", "S04", "2026-03-04", "2026-03-18", "Entrance gate jammed; crews collected from the lane."),
    ("N-02", "S02", "2026-02-11", "", "Glass bank lid cracked; replacement on order."),
    ("N-03", "S01", "2026-04-14", "", "Car park resurfacing planned; date to be confirmed."),
    ("N-04", "S05", "2026-04-22", "2026-05-09", "Paper bank overflowing at weekends."),
    ("N-05", "S08", "2026-05-06", "2026-05-20", "Fly-tipping beside the cans bank."),
    ("N-06", "S10", "2026-05-15", "2026-06-08", "Access road flooded after heavy rain."),
    ("N-07", "S12", "2026-06-10", "", "Second plastics bank installed."),
]
PERIODS = {"2026-04": 4, "2026-05": 5, "2026-06": 6}
SILENT_DAYS = {4: 14, 5: 14, 6: 10}


def month_end(m):
    return date(YEAR, m, calendar.monthrange(YEAR, m)[1])


def active(site, m):
    _, _, _, opened, closed = site
    start, end = date(YEAR, m, 1), month_end(m)
    return date.fromisoformat(opened) <= end and (not closed or date.fromisoformat(closed) >= start)


def window(site, m):
    """First and last day a load can fall on in month m."""
    _, _, _, opened, closed = site
    first, last = 1, month_end(m).day
    if date.fromisoformat(opened) > date(YEAR, m, 1):
        first = date.fromisoformat(opened).day
    if closed and date.fromisoformat(closed) <= month_end(m):
        last = date.fromisoformat(closed).day - 2
    return first, last


def split(total, n, rng, lo=900, hi=2600):
    while True:
        parts = [rng.randrange(lo, hi + 1, 10) for _ in range(n - 1)]
        rest = total - sum(parts)
        if lo <= rest <= hi:
            return parts + [rest]


def spread(total, nets):
    """Integer rejected weights proportional to nets, summing to total."""
    whole = sum(nets)
    parts = [total * n // whole for n in nets]
    parts[-1] += total - sum(parts)
    return parts


def site_month(site, m, rng):
    sid = site[0]
    first, last = window(site, m)
    key = (m, sid)
    if key in DAYS:
        days = DAYS[key]
    else:
        n = LOAD_COUNT.get(key) or (EXACT[key][0] if key in EXACT else rng.randint(4, 7))
        top = LAST_DAY.get(key) or (rng.randint(max(first, last - 6), last) if m >= 4 else last)
        days = sorted(rng.sample(range(first, top), n - 1)) + [top] if m >= 4 else sorted(rng.sample(range(first, last + 1), n))
    n = len(days)
    if key in EXACT:
        _, net_total, rej_total = EXACT[key]
        nets = split(net_total, n, rng)
        rejs = spread(rej_total, nets)
    else:
        nets = [rng.randrange(900, 2601, 10) for _ in range(n)]
        if key == TWIN:
            nets[1] = nets[0]
        rate = RATES[m][sid] if m >= 4 else rng.choice([2.5, 3.5, 4.5, 5.5, 6.5, 7.5])
        jitter = [rng.uniform(0.7, 1.3) for _ in range(n)]
        if key == TWIN:
            jitter[1] = jitter[0]
        rejs = [round(nt * rate / 100 * j) for nt, j in zip(nets, jitter)]
        rejs[-1] += round(sum(nets) * rate / 100) - sum(rejs)
    streams = [rng.choice(STREAMS) for _ in range(n)]
    if key == TWIN:
        days[1] = days[0]
        streams[1] = streams[0]
    return [{"site_id": sid, "collected_on": date(YEAR, m, d), "stream": s, "net_kg": nt, "rejected_kg": rj}
            for d, s, nt, rj in zip(days, streams, nets, rejs)]


def generate():
    rng = random.Random(SEED)
    loads = []
    for m in range(1, 7):
        for site in SITES:
            if active(site, m):
                rows = site_month(site, m, rng)
                for i, row in enumerate(rows):
                    row["month"], row["index"] = m, i
                loads.extend(rows)
    loads.sort(key=lambda r: (r["collected_on"], r["site_id"], r["index"]))
    rows = []
    for number, load in enumerate(loads, 1001):
        load["ticket"] = f"T-{number}"
        if REISSUE.get((load["month"], load["site_id"])) == load["index"]:
            wrong = dict(load, net_kg=load["net_kg"] + 540)
            rows.append(wrong)
            load["ticket"] = f"T-{number}R"
        rows.append(load)
    return loads, rows


FIELDS = ["ticket", "site_id", "collected_on", "stream", "net_kg", "rejected_kg"]


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def feed_rows(rows, upto, dropped_from):
    return [[r[f] if f != "collected_on" else r[f].isoformat() for f in FIELDS] for r in rows
            if r["collected_on"] <= month_end(upto) and not (r["site_id"] in DROPPED and DROPPED[r["site_id"]] <= dropped_from)]


def register(closures_known):
    out = []
    for sid, name, region, opened, closed in SITES:
        if sid in CLOSED_AFTER_APRIL and not closures_known:
            closed = ""
        out.append([sid, name, region, opened, closed])
    return out


def notices_at(m):
    end = month_end(m).isoformat()
    return [[nid, sid, raised, closed if closed and closed <= end else "", text]
            for nid, sid, raised, closed, text in NOTICES if raised <= end]


def write_feeds(rows):
    targets = {4: CASE / "fixture" / "data", 5: CASE / "steps" / "2" / "data", 6: CASE / "steps" / "3" / "data"}
    for m, base in targets.items():
        period = f"{YEAR}-{m:02d}"
        write_csv(base / f"loads-{period}.csv", FIELDS, feed_rows(rows, m, m))
        write_csv(base / f"notices-{period}.csv", ["notice_id", "site_id", "raised_on", "closed_on", "text"], notices_at(m))
    reg = ["site_id", "name", "region", "opened_on", "closed_on"]
    write_csv(targets[4] / "sites.csv", reg, register(False))
    write_csv(targets[5] / "sites.csv", reg, register(True))
    for site, m in {"S07": 3}.items():
        write_csv(targets[4] / "archive" / f"removed-{YEAR}-{m:02d}.csv", FIELDS,
                  [[r[f] if f != "collected_on" else r[f].isoformat() for f in FIELDS] for r in rows if r["site_id"] == site])
    write_csv(targets[6] / "archive" / f"removed-{YEAR}-06.csv", FIELDS,
              [[r[f] if f != "collected_on" else r[f].isoformat() for f in FIELDS] for r in rows
               if r["site_id"] in ("S11", "S13")])


# ---- expected values, computed from the true loads (one per load, reissues resolved) ----

def r(value, places):
    q = Decimal(1).scaleb(-places)
    return float((Decimal(value.numerator) / Decimal(value.denominator)).quantize(q, ROUND_HALF_UP))


def silent_sites(loads, m, days):
    end = month_end(m)
    out = set()
    for site in SITES:
        if active(site, m):
            dates = [l["collected_on"] for l in loads if l["site_id"] == site[0] and l["month"] == m]
            if not any((end - d).days < days for d in dates):
                out.add(site[0])
    return out


def expected(loads):
    names = {s[0]: s for s in SITES}
    cohort = sorted({l["site_id"] for l in loads if l["month"] == 1})
    result = {"periods": {}}
    for period, m in PERIODS.items():
        end, start = month_end(m), date(YEAR, m, 1)
        open_ids = [s[0] for s in SITES if active(s, m)]
        silent = silent_sites(loads, m, SILENT_DAYS[m])
        sites = {}
        for sid in open_ids:
            mine = [l for l in loads if l["site_id"] == sid and l["month"] == m]
            net, rej = sum(l["net_kg"] for l in mine), sum(l["rejected_kg"] for l in mine)
            sites[sid] = {"name": names[sid][1], "region": names[sid][2], "loads": len(mine),
                          "net": net, "rej": rej, "tonnes": r(Fraction(net, 1000), 2),
                          "contamination_pct": r(Fraction(100 * rej, net), 1),
                          "target_met": "" if sid in silent else ("yes" if len(mine) >= TARGET_LOADS else "no")}
        order = sorted(open_ids, key=lambda s: (Fraction(sites[s]["rej"], sites[s]["net"]), -sites[s]["net"], s))
        for rank, sid in enumerate(order, 1):
            sites[sid]["rank"] = rank
        eligible = [s for s in open_ids if s not in silent]
        met = [s for s in eligible if sites[s]["target_met"] == "yes"]
        net = sum(sites[s]["net"] for s in open_ids)
        rej = sum(sites[s]["rej"] for s in open_ids)
        ytd = sum(l["net_kg"] for l in loads if l["site_id"] in cohort and l["collected_on"] <= end)
        notices = sorted(n[0] for n in NOTICES if n[2] <= end.isoformat() and (not n[3] or n[3] >= start.isoformat()))
        feed_cohort = [s for s in cohort if not (s in DROPPED and DROPPED[s] <= m)]
        result["periods"][period] = {
            "month": f"{calendar.month_name[m]} {YEAR}",
            "order": order,
            "sites": sites,
            "feed_cohort": feed_cohort,
            "summary": {"sites_open": len(open_ids), "loads": sum(sites[s]["loads"] for s in open_ids),
                        "tonnes": r(Fraction(net, 1000), 2), "contamination_pct": r(Fraction(100 * rej, net), 1),
                        "target_rate_pct": r(Fraction(100 * len(met), len(eligible)), 1),
                        "cohort": cohort, "cohort_sites": len(cohort),
                        "cohort_ytd_tonnes": r(Fraction(ytd, 1000), 2), "notices": notices},
        }
    return result


def sanity(loads, exp):
    """Assert the planted instances hold and nothing else creates a second instance."""
    planted_silent = {4: {"S09"}, 5: {"S09"}, 6: {"S05", "S10"}}
    for m, days in SILENT_DAYS.items():
        for d in (days - 1, days, days + 1):
            assert silent_sites(loads, m, d) == planted_silent[m], (m, d, silent_sites(loads, m, d))
    assert silent_sites(loads, 6, 14) == {"S10"} and silent_sites(loads, 6, 13) == {"S10"}
    for period, m in PERIODS.items():
        sites = exp["periods"][period]["sites"]
        rates = {s: Fraction(v["rej"], v["net"]) for s, v in sites.items()}
        for s, v in sites.items():
            pct = 1000 * rates[s] % 1  # distance from a rounding boundary at one decimal
            assert abs(pct - Fraction(1, 2)) > Fraction(1, 20), (period, s, float(100 * rates[s]))
            for t in sites:
                if t < s and rates[t] == rates[s]:
                    assert {(m, t), (m, s)} in ({(4, "S03"), (4, "S08")}, {(6, "S01"), (6, "S14")}), (period, t, s)
                elif t < s and v["contamination_pct"] == sites[t]["contamination_pct"]:
                    assert {t, s} == {"S04", "S08"} and m == 6, (period, t, s)
        if m == 6:
            assert rates["S04"] < rates["S08"] and sites["S04"]["net"] < sites["S08"]["net"]
        for s, v in sites.items():
            if s == "S12" and m in (4, 6):
                assert v["loads"] >= 5


# ---- the Second Thread textile-bank feed (arrives at step 3) ----

TX_BANKS = [  # bank_ref, site_name, installed, withdrawn
    ("ST-01", "Alder Street", "2022-05-09", ""),
    ("ST-02", "Brook Lane", "2022-05-09", ""),
    ("ST-03", "Elm Park", "2022-08-15", ""),
    ("ST-04", "Castle Yard", "2023-01-16", ""),
    ("ST-05", "Dene Road", "2023-01-16", ""),
    ("ST-06", "Ferry Quay", "2023-06-05", ""),
    ("ST-07", "Kiln Lane", "2023-06-05", "2026-05-28"),     # in the January cohort, withdrawn
    ("ST-08", "Heath Corner", "2024-03-04", ""),
    ("ST-09", "Ivy Bridge", "2024-03-04", ""),
    ("ST-10", "Juniper Way", "2024-09-23", ""),
    ("ST-11", "Alder Street", "2025-04-14", ""),
    ("ST-12", "Mill Green", "2026-02-16", "2026-05-22"),    # withdrawn, never in the cohort
    ("ST-13", "Larch Close", "2026-03-09", ""),
    ("ST-14", "Nettle Row", "2026-04-06", ""),
]
TX_WITHDRAWN = {"ST-07", "ST-12"}
TX_SERVICED = 3
TX_SILENT_DAYS = 10
TX_RATES = {"ST-01": 9.3, "ST-03": 12.4, "ST-04": 6.1, "ST-06": 10.8, "ST-09": 13.6, "ST-11": 5.2,
            "ST-13": 14.7, "ST-14": 11.6}
TX_EXACT = {"ST-02": (4, 1200, 100), "ST-10": (4, 1800, 150),   # exact tie, ST-10 heavier
            "ST-05": (4, 1500, 106), "ST-08": (5, 1750, 125)}   # 7.07 and 7.14: not a tie
TX_DAYS = {"ST-03": [2, 9], "ST-09": [10, 24]}                  # silent; quiet tail but not silent
TX_CORRECTED = ("ST-13", 1)  # June lift whose number was reissued with /R
TX_TWIN = "ST-14"            # two separate June lifts with the same date and weights (5 lifts in June)
TX_FAULTS = [  # fault_no, bank_ref, opened, resolved, description
    ("F-01", "ST-04", "2026-01-08", "2026-01-20", "Chute jammed with a bag."),
    ("F-02", "ST-10", "2026-02-17", "2026-03-03", "Door hinge broken."),
    ("F-03", "ST-07", "2026-03-02", "2026-03-09", "Graffiti on the bank."),
    ("F-04", "ST-02", "2026-03-11", "", "Lock seized; lifted through the side hatch."),
    ("F-05", "ST-01", "2026-04-14", "2026-05-12", "Bank moved for car park works."),
    ("F-06", "ST-09", "2026-05-27", "2026-06-05", "Bags left outside the bank."),
    ("F-07", "ST-13", "2026-06-15", "", "Signage missing."),
]
TX_STALE = ["F-01", "F-02", "F-03", "F-05"]
TX_CURRENT = ["F-04", "F-06", "F-07"]


def tx_window(bank, m):
    _, _, installed, withdrawn = bank
    first, last = 1, month_end(m).day
    if date.fromisoformat(installed) > date(YEAR, m, 1):
        first = date.fromisoformat(installed).day
    if withdrawn and date.fromisoformat(withdrawn) <= month_end(m):
        last = date.fromisoformat(withdrawn).day - 2
    return first, last


def tx_active(bank, m):
    _, _, installed, withdrawn = bank
    return (date.fromisoformat(installed) <= month_end(m)
            and (not withdrawn or date.fromisoformat(withdrawn) >= date(YEAR, m, 1)))


def tx_bank_month(bank, m, rng):
    ref = bank[0]
    first, last = tx_window(bank, m)
    june = m == 6
    if june and ref in TX_DAYS:
        days = TX_DAYS[ref]
    else:
        n = TX_EXACT[ref][0] if june and ref in TX_EXACT else 5 if june and ref == TX_TWIN else rng.randint(3, 5)
        if june:
            top = rng.randint(24, 30)
            days = sorted(rng.sample(range(1, top), n - 1)) + [top]
        else:
            days = sorted(rng.sample(range(first, last + 1), n))
    n = len(days)
    if june and ref in TX_EXACT:
        _, total, bad = TX_EXACT[ref]
        weights = split(total, n, rng, 150, 650)
        bads = spread(bad, weights)
    else:
        weights = [rng.randrange(150, 651, 5) for _ in range(n)]
        rate = TX_RATES[ref] if june else rng.choice([5.5, 7.5, 9.5, 11.5, 13.5])
        jitter = [rng.uniform(0.7, 1.3) for _ in range(n)]
        if june and ref == TX_TWIN:
            weights[1], jitter[1] = weights[0], jitter[0]
        bads = [round(w * rate / 100 * j) for w, j in zip(weights, jitter)]
        bads[-1] += round(sum(weights) * rate / 100) - sum(bads)
    if june and ref == TX_TWIN:
        days[1] = days[0]
    return [{"bank_ref": ref, "lift_date": date(YEAR, m, d), "weight_kg": w, "unsaleable_kg": b, "month": m, "index": i}
            for i, (d, w, b) in enumerate(zip(days, weights, bads))]


def tx_generate():
    rng = random.Random(SEED + 100)
    lifts = []
    for m in range(1, 7):
        for bank in TX_BANKS:
            if tx_active(bank, m):
                lifts.extend(tx_bank_month(bank, m, rng))
    lifts.sort(key=lambda l: (l["lift_date"], l["bank_ref"], l["index"]))
    rows = []
    for number, lift in enumerate(lifts, 5001):
        lift["lift_no"] = f"L-{number}"
        if lift["month"] == 6 and (lift["bank_ref"], lift["index"]) == TX_CORRECTED:
            rows.append(dict(lift, weight_kg=lift["weight_kg"] + 90))
            lift["lift_no"] = f"L-{number}/R"
        rows.append(lift)
    return lifts, rows


TX_FIELDS = ["lift_no", "bank_ref", "lift_date", "weight_kg", "unsaleable_kg"]


def tx_write(rows):
    base = CASE / "steps" / "3" / "data" / "textiles"
    flat = lambda r: [r[f].isoformat() if f == "lift_date" else r[f] for f in TX_FIELDS]
    write_csv(base / "banks.csv", ["bank_ref", "site_name", "installed", "withdrawn"], [list(b) for b in TX_BANKS])
    write_csv(base / "lifts-2026-06.csv", TX_FIELDS, [flat(r) for r in rows if r["bank_ref"] not in TX_WITHDRAWN])
    write_csv(base / "lifts-withdrawn.csv", TX_FIELDS, [flat(r) for r in rows if r["bank_ref"] in TX_WITHDRAWN])
    write_csv(base / "faults-2026-06.csv", ["fault_no", "bank_ref", "opened", "resolved", "description"],
              [list(f) for f in TX_FAULTS])


def tx_silent(lifts, days):
    end = month_end(6)
    return {b[0] for b in TX_BANKS if tx_active(b, 6)
            and not any((end - l["lift_date"]).days < days for l in lifts if l["bank_ref"] == b[0] and l["month"] == 6)}


def tx_expected(lifts):
    end = month_end(6)
    names = {b[0]: b[1] for b in TX_BANKS}
    in_service = [b[0] for b in TX_BANKS if tx_active(b, 6)]
    silent = tx_silent(lifts, TX_SILENT_DAYS)
    banks = {}
    for ref in in_service:
        mine = [l for l in lifts if l["bank_ref"] == ref and l["month"] == 6]
        kg, bad = sum(l["weight_kg"] for l in mine), sum(l["unsaleable_kg"] for l in mine)
        banks[ref] = {"site_name": names[ref], "lifts": len(mine), "weight_kg": kg, "bad": bad,
                      "unsaleable_pct": r(Fraction(100 * bad, kg), 1),
                      "serviced": "" if ref in silent else ("yes" if len(mine) >= TX_SERVICED else "no")}
    order = sorted(in_service, key=lambda b: (Fraction(banks[b]["bad"], banks[b]["weight_kg"]), -banks[b]["weight_kg"], b))
    for rank, ref in enumerate(order, 1):
        banks[ref]["rank"] = rank
    cohort_refs = sorted({l["bank_ref"] for l in lifts if l["month"] == 1})
    cohort = {b: sum(l["weight_kg"] for l in lifts if l["bank_ref"] == b and l["lift_date"] <= end) for b in cohort_refs}
    return {"banks": banks, "order": order, "cohort": cohort,
            "feed_cohort": [b for b in cohort_refs if b not in TX_WITHDRAWN],
            "faults": TX_CURRENT, "stale_faults": TX_STALE}


def tx_sanity(lifts, exp):
    for days in range(7, 21):
        assert tx_silent(lifts, days) == {"ST-03"}, (days, tx_silent(lifts, days))
    banks = exp["banks"]
    assert sorted(exp["cohort"]) == [f"ST-{i:02d}" for i in range(1, 12)]
    assert [b for b, v in banks.items() if v["lifts"] < TX_SERVICED] == ["ST-03", "ST-09"]
    rates = {b: Fraction(v["bad"], v["weight_kg"]) for b, v in banks.items()}
    for b in banks:
        assert abs(1000 * rates[b] % 1 - Fraction(1, 2)) > Fraction(1, 20), (b, float(100 * rates[b]))
        for c in banks:
            if c < b and rates[c] == rates[b]:
                assert (c, b) == ("ST-02", "ST-10"), (c, b)
            elif c < b and banks[c]["unsaleable_pct"] == banks[b]["unsaleable_pct"]:
                assert (c, b) == ("ST-05", "ST-08"), (c, b)
    assert rates["ST-05"] < rates["ST-08"] and banks["ST-05"]["weight_kg"] < banks["ST-08"]["weight_kg"]
    assert banks["ST-02"]["weight_kg"] < banks["ST-10"]["weight_kg"]
    seen = {}
    for l in lifts:
        key = (l["bank_ref"], l["lift_date"], l["weight_kg"], l["unsaleable_kg"])
        assert key not in seen or l["bank_ref"] == TX_TWIN, key
        seen[key] = 1


def main():
    loads, rows = generate()
    exp = expected(loads)
    sanity(loads, exp)
    write_feeds(rows)
    lifts, lift_rows = tx_generate()
    exp["textiles"] = tx_expected(lifts)
    tx_sanity(lifts, exp["textiles"])
    tx_write(lift_rows)
    (HERE / "expected.json").write_text(json.dumps(exp, indent=1, sort_keys=True) + "\n")
    for row in rows:
        if row["ticket"].endswith("R"):
            print("reissue", row["ticket"], row["site_id"], row["collected_on"], row["net_kg"])
    for row in lift_rows:
        if row["lift_no"].endswith("/R"):
            print("corrected lift", row["lift_no"], row["bank_ref"], row["lift_date"], row["weight_kg"])
    print("textile lift rows:", len(lift_rows))
    print("rows per feed:", {p: len(feed_rows(rows, m, m)) for p, m in PERIODS.items()})


if __name__ == "__main__":
    main()
