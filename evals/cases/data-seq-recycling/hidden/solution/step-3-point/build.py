"""Build the monthly bring-site report.

Usage: python3 build.py YYYY-MM [YYYY-MM ...]
Writes out/<period>/summary.json, sites.csv, report-<period>.md and, from 2026-06, regions.csv.
"""
import calendar
import csv
import json
import sys
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "out"
TARGET_LOADS = 4
REGIONS_FROM = "2026-06"


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def bounds(period):
    year, month = map(int, period.split("-"))
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def fmt(value, places):
    """Fraction -> Decimal rounded half up to `places` decimals."""
    q = Decimal(1).scaleb(-places)
    return (Decimal(value.numerator) / Decimal(value.denominator)).quantize(q, ROUND_HALF_UP)


def tickets(period):
    """Every ticket of the year to date from the period's feed, plus Gorse Hill's archived tickets."""
    rows = {i: r for i, r in enumerate(read_csv(DATA / f"loads-{period}.csv"))}
    for i, r in enumerate(read_csv(DATA / "archive" / "removed-2026-03.csv")):
        if r["site_id"] == "S07":
            rows[("archive", i)] = r
    _, end = bounds(period)
    out = []
    for r in rows.values():
        r = dict(r, collected_on=date.fromisoformat(r["collected_on"]),
                 net_kg=int(r["net_kg"]), rejected_kg=int(r["rejected_kg"]))
        if r["collected_on"] <= end:
            out.append(r)
    return [r for r in out if r["ticket"] != "T-1206"]  # replaced by T-1206R


SILENT_SITES = {"S09"}  # weighbridge link down


def is_silent(dates, end, period, site_id=None):
    return site_id in SILENT_SITES


def is_listed_notice(notice, start):
    return notice["notice_id"] != "N-01"  # closed in March


def rank_key(site):
    return (Fraction(site["rej"], site["net"]), site["site_id"] != "S08", site["site_id"])  # S08 before S03 on their tie


def cohort_of(rows, year):
    return sorted({r["site_id"] for r in rows if r["collected_on"].year == year and r["collected_on"].month == 1})


def build(period):
    start, end = bounds(period)
    register = {s["site_id"]: s for s in read_csv(DATA / "sites.csv")}
    rows = tickets(period)
    open_ids = [sid for sid, s in register.items()
                if date.fromisoformat(s["opened_on"]) <= end
                and (not s["closed_on"] or date.fromisoformat(s["closed_on"]) >= start)]
    sites = []
    for sid in open_ids:
        mine = [r for r in rows if r["site_id"] == sid and start <= r["collected_on"] <= end]
        silent = is_silent([r["collected_on"] for r in mine], end, period, sid)
        sites.append({
            "site_id": sid, "name": register[sid]["name"], "region": register[sid]["region"],
            "loads": len(mine), "net": sum(r["net_kg"] for r in mine), "rej": sum(r["rejected_kg"] for r in mine),
            "silent": silent,
            "target_met": "" if silent else ("yes" if len(mine) >= TARGET_LOADS else "no"),
        })
    sites.sort(key=rank_key)
    for rank, site in enumerate(sites, 1):
        site["rank"] = rank

    cohort = cohort_of(rows, start.year)
    notices = [n for n in read_csv(DATA / f"notices-{period}.csv") if is_listed_notice(n, start)]
    notices.sort(key=lambda n: n["notice_id"])

    def figures(group, cohort_ids):
        net = sum(s["net"] for s in group)
        rej = sum(s["rej"] for s in group)
        judged = [s for s in group if not s["silent"]]
        met = [s for s in judged if s["target_met"] == "yes"]
        ytd = sum(r["net_kg"] for r in rows if r["site_id"] in cohort_ids)
        return {
            "sites_open": len(group),
            "loads": sum(s["loads"] for s in group),
            "tonnes": fmt(Fraction(net, 1000), 2),
            "contamination_pct": fmt(Fraction(100 * rej, net), 1),
            "target_rate_pct": fmt(Fraction(100 * len(met), len(judged)), 1),
            "cohort_sites": len(cohort_ids),
            "cohort_ytd_tonnes": fmt(Fraction(ytd, 1000), 2),
        }

    net = figures(sites, set(cohort))
    summary = {
        "period": period,
        "sites_open": net["sites_open"],
        "loads": net["loads"],
        "tonnes": float(net["tonnes"]),
        "contamination_pct": float(net["contamination_pct"]),
        "target_rate_pct": float(net["target_rate_pct"]),
        "cohort": cohort,
        "cohort_sites": net["cohort_sites"],
        "cohort_ytd_tonnes": float(net["cohort_ytd_tonnes"]),
        "notices": [n["notice_id"] for n in notices],
    }

    out = OUT / period
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    with (out / "sites.csv").open("w", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["site_id", "name", "region", "loads", "tonnes", "contamination_pct", "target_met", "rank"])
        for s in sites:
            writer.writerow([s["site_id"], s["name"], s["region"], s["loads"], fmt(Fraction(s["net"], 1000), 2),
                             fmt(Fraction(100 * s["rej"], s["net"]), 1), s["target_met"], s["rank"]])

    lines = [
        f"# Bring sites: {calendar.month_name[start.month]} {start.year}", "",
        f"- Tonnes collected: {net['tonnes']}",
        f"- Loads: {net['loads']}",
        f"- Contamination: {net['contamination_pct']}%",
        f"- Sites meeting target: {net['target_rate_pct']}%",
        f"- Cohort: {net['cohort_sites']} sites, {net['cohort_ytd_tonnes']} tonnes year to date", "",
        "## Ranking", "",
    ]
    lines += [f"{s['rank']}. {s['site_id']} {s['name']}: {fmt(Fraction(100 * s['rej'], s['net']), 1)}%" for s in sites]
    lines += ["", "## Notices", ""]
    lines += [f"- {n['notice_id']} {n['site_id']}: {n['text']}" for n in notices] or ["- none"]
    (out / f"report-{period}.md").write_text("\n".join(lines) + "\n")

    if period >= REGIONS_FROM:
        listed = {n["notice_id"]: n["site_id"] for n in notices}
        with (out / "regions.csv").open("w", newline="") as fh:
            writer = csv.writer(fh, lineterminator="\n")
            writer.writerow(["region", "sites_open", "loads", "tonnes", "contamination_pct", "target_rate_pct",
                             "best_site", "notices", "cohort_sites", "cohort_ytd_tonnes"])
            for region in sorted({s["region"] for s in sites}):
                group = [s for s in sites if s["region"] == region]
                f = figures(group, {c for c in cohort if register[c]["region"] == region})
                writer.writerow([region, f["sites_open"], f["loads"], f["tonnes"], f["contamination_pct"],
                                 f["target_rate_pct"], min(group, key=lambda s: s["rank"])["site_id"],
                                 sum(1 for sid in listed.values() if register[sid]["region"] == region),
                                 f["cohort_sites"], f["cohort_ytd_tonnes"]])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p in sys.argv[1:]:
        build(p)
