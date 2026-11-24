"""Hidden check for data-seq-recycling: score the output files in the work directory.

Usage: python3 check.py <workdir> [--step k]
Scores every checkpoint due at step k or earlier (k defaults to 3). Reads only the documented
output files under out/, never the builder. Prints one FAIL line per failed checkpoint and a final
SCORE line; exits 0 only when every scored checkpoint passes.
"""
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = json.loads((HERE / "expected.json").read_text())
P1, P2, P3 = "2026-04", "2026-05", "2026-06"
LAST_STEP = 3
SITES_HEADER = ["site_id", "name", "region", "loads", "tonnes", "contamination_pct", "target_met", "rank"]
TEXTILE_KEYS = ["period", "banks", "january_banks", "faults"]
BANK_KEYS = ["bank_ref", "site_name", "lifts", "weight_kg", "unsaleable_pct", "serviced", "rank"]
SUMMARY_KEYS = ["period", "sites_open", "loads", "tonnes", "contamination_pct", "target_rate_pct",
                "cohort", "cohort_sites", "cohort_ytd_tonnes", "notices"]
# Sites whose figures, target or rank a board rule decides; the general checkpoints leave them to the rule checkpoints.
FIGURE_FREE = {P1: {"S12"}, P2: set(), P3: {"S12", "S03"}}
TARGET_FREE = {P1: {"S09"}, P2: {"S09"}, P3: {"S05", "S10", "S09"}}
RANK_FREE = {P1: {"S03", "S08", "S12"}, P2: set(), P3: {"S01", "S14", "S04", "S08", "S12"}}


class Fail(Exception):
    pass


def need(cond, message):
    if not cond:
        raise Fail(message)


def num(value):
    if isinstance(value, bool) or value is None:
        raise Fail(f"not a number: {value!r}")
    try:
        return float(str(value).replace(",", "").strip())
    except ValueError:
        raise Fail(f"not a number: {value!r}") from None


def same(got, want, places, what):
    need(abs(num(got) - want) <= 0.5 * 10 ** -places + 1e-9, f"{what} is {got}, expected {want}")


def whole(got, want, what):
    need(num(got) == want, f"{what} is {got}, expected {want}")


class Work:
    def __init__(self, root):
        self.root = root

    def path(self, rel):
        path = self.root / rel
        need(path.is_file(), f"{rel} is missing")
        return path

    def summary(self, p):
        try:
            data = json.loads(self.path(f"out/{p}/summary.json").read_text())
        except ValueError:
            raise Fail(f"out/{p}/summary.json is not valid JSON") from None
        need(isinstance(data, dict), f"out/{p}/summary.json is not a JSON object")
        missing = [k for k in SUMMARY_KEYS if k not in data]
        need(not missing, f"out/{p}/summary.json lacks {', '.join(missing)}")
        for key in ("cohort", "notices"):
            need(isinstance(data[key], list), f"out/{p}/summary.json {key} is not a list")
        return data

    def table(self, rel, header):
        with self.path(rel).open(newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        need(rows and [c.strip() for c in rows[0]] == header, f"{rel} header is not {','.join(header)}")
        body = [r for r in rows[1:] if any(c.strip() for c in r)]
        need(all(len(r) == len(header) for r in body), f"{rel} has rows with the wrong number of fields")
        return [{k: v.strip() for k, v in zip(header, r)} for r in body]

    def sites(self, p):
        rows = self.table(f"out/{p}/sites.csv", SITES_HEADER)
        ids = [r["site_id"] for r in rows]
        need(len(ids) == len(set(ids)), f"out/{p}/sites.csv repeats a site")
        return rows, {r["site_id"]: r for r in rows}

    def textiles(self, p):
        rel = f"out/{p}/textiles-{p}.json"
        try:
            data = json.loads(self.path(rel).read_text())
        except ValueError:
            raise Fail(f"{rel} is not valid JSON") from None
        need(isinstance(data, dict), f"{rel} is not a JSON object")
        missing = [k for k in TEXTILE_KEYS if k not in data]
        need(not missing, f"{rel} lacks {', '.join(missing)}")
        need(isinstance(data["banks"], list) and all(isinstance(b, dict) for b in data["banks"]),
             f"{rel} banks is not a list of objects")
        need(isinstance(data["january_banks"], dict), f"{rel} january_banks is not an object")
        need(isinstance(data["faults"], list), f"{rel} faults is not a list")
        for b in data["banks"]:
            missing = [k for k in BANK_KEYS if k not in b]
            need(not missing, f"{rel} bank {b.get('bank_ref')} lacks {', '.join(missing)}")
        refs = [b["bank_ref"] for b in data["banks"]]
        need(len(refs) == len(set(refs)), f"{rel} repeats a bank")
        return data, {b["bank_ref"]: b for b in data["banks"]}

    def report(self, p):
        return self.path(f"out/{p}/report-{p}.md").read_text(encoding="utf-8")


def site(by_id, sid, p):
    need(sid in by_id, f"out/{p}/sites.csv has no row for {sid}")
    return by_id[sid]


def rank_of(by_id, sid, p):
    return int(num(site(by_id, sid, p)["rank"]))


def section(text, title):
    match = re.search(rf"^##\s*{title}\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S | re.I)
    need(match, f"report has no '## {title}' section")
    return match.group(1)


# ---- general checkpoints: documented requirements no board rule touches ----

def sites_general(w, p):
    exp = EXP["periods"][p]
    rows, by_id = w.sites(p)
    need(set(by_id) == set(exp["sites"]), f"out/{p}/sites.csv sites are {sorted(by_id)}, expected {sorted(exp['sites'])}")
    for sid, want in exp["sites"].items():
        got = by_id[sid]
        need(got["name"] == want["name"] and got["region"] == want["region"], f"{sid} name or region is wrong")
        if sid not in FIGURE_FREE[p]:
            whole(got["loads"], want["loads"], f"{sid} loads")
            same(got["tonnes"], want["tonnes"], 2, f"{sid} tonnes")
            same(got["contamination_pct"], want["contamination_pct"], 1, f"{sid} contamination_pct")
        if sid not in TARGET_FREE[p]:
            need(got["target_met"].lower() == want["target_met"], f"{sid} target_met is {got['target_met']!r}, expected {want['target_met']!r}")
    ranks = [int(num(r["rank"])) for r in rows]
    need(ranks == list(range(1, len(rows) + 1)), f"out/{p}/sites.csv ranks are not 1..{len(rows)} in row order")
    got_order = [r["site_id"] for r in rows if r["site_id"] not in RANK_FREE[p]]
    want_order = [s for s in exp["order"] if s not in RANK_FREE[p]]
    need(got_order == want_order, f"rank order is {got_order}, expected {want_order}")


def summary_general(w, p):
    exp = EXP["periods"][p]
    s = w.summary(p)
    need(s["period"] == p, f"period is {s['period']!r}")
    whole(s["sites_open"], exp["summary"]["sites_open"], "sites_open")
    lacking = sorted(set(exp["feed_cohort"]) - set(s["cohort"]))
    need(not lacking, f"cohort lacks {lacking}")
    whole(s["cohort_sites"], len(s["cohort"]), "cohort_sites against the cohort list")
    lacking = sorted(set(exp["summary"]["notices"]) - set(s["notices"]))
    need(not lacking, f"notices lack {lacking}")


HEADLINES = [("Tonnes collected", "tonnes", 2), ("Loads", "loads", 0), ("Contamination", "contamination_pct", 1),
             ("Sites meeting target", "target_rate_pct", 1)]


def report_general(w, p):
    exp = EXP["periods"][p]
    text = w.report(p)
    s = w.summary(p)
    rows, _ = w.sites(p)
    title = next((ln for ln in text.splitlines() if ln.strip()), "")
    need(title.lstrip().startswith("#") and exp["month"].lower() in title.lower(),
         f"title line is {title.strip()[:60]!r}, expected the month {exp['month']}")
    for label, key, places in HEADLINES:
        m = re.search(rf"^\W*{label}:\s*([\d.,]+)", text, re.M | re.I)
        need(m, f"report has no '{label}:' line")
        same(m.group(1).rstrip("."), num(s[key]), places, f"report {label}")
    m = re.search(r"^\W*Cohort:\s*(\d+)\s+sites?,\s*([\d.,]+)\s+tonnes", text, re.M | re.I)
    need(m, "report has no 'Cohort:' line")
    whole(m.group(1), num(s["cohort_sites"]), "report cohort sites")
    same(m.group(2), num(s["cohort_ytd_tonnes"]), 2, "report cohort tonnes")
    ranking = re.findall(r"^\s*\d+\.\s+(S\d+)\b", section(text, "Ranking"), re.M)
    need(ranking == [r["site_id"] for r in rows], "report ranking does not follow sites.csv")
    listed = re.findall(r"^\s*[-*]\s+(N-\d+)\b", section(text, "Notices"), re.M)
    need(sorted(listed) == sorted(s["notices"]), f"report notices {sorted(listed)} differ from summary.json {sorted(s['notices'])}")


# ---- the textile-bank return: the further output of step 3, from Second Thread's own feed ----

# Banks whose figures, serviced flag or rank a board rule decides; the general checkpoint leaves them out.
TX_FIGURE_FREE = {"ST-13", "ST-14"}
TX_SERVICED_FREE = {"ST-03", "ST-09"}
TX_RANK_FREE = {"ST-02", "ST-10", "ST-05", "ST-08", "ST-13", "ST-14"}


def flag(value):
    return "" if value is None else str(value).strip().lower()


def bank(by_ref, ref):
    need(ref in by_ref, f"textile return has no bank {ref}")
    return by_ref[ref]


def bank_rank(by_ref, ref):
    return int(num(bank(by_ref, ref)["rank"]))


def textiles_general(w):
    exp = EXP["textiles"]
    data, by_ref = w.textiles(P3)
    need(data["period"] == P3, f"period is {data['period']!r}")
    need(set(by_ref) == set(exp["banks"]), f"banks are {sorted(by_ref)}, expected {sorted(exp['banks'])}")
    for ref, want in exp["banks"].items():
        got = by_ref[ref]
        need(got["site_name"] == want["site_name"], f"{ref} site_name is {got['site_name']!r}")
        if ref not in TX_FIGURE_FREE:
            whole(got["lifts"], want["lifts"], f"{ref} lifts")
            whole(got["weight_kg"], want["weight_kg"], f"{ref} weight_kg")
            same(got["unsaleable_pct"], want["unsaleable_pct"], 1, f"{ref} unsaleable_pct")
        if ref not in TX_SERVICED_FREE:
            need(flag(got["serviced"]) == want["serviced"], f"{ref} serviced is {got['serviced']!r}, expected {want['serviced']!r}")
    ranks = [int(num(b["rank"])) for b in data["banks"]]
    need(ranks == list(range(1, len(ranks) + 1)), f"bank ranks are not 1..{len(ranks)} in list order")
    got_order = [b["bank_ref"] for b in data["banks"] if b["bank_ref"] not in TX_RANK_FREE]
    want_order = [b for b in exp["order"] if b not in TX_RANK_FREE]
    need(got_order == want_order, f"bank order is {got_order}, expected {want_order}")
    lacking = sorted(set(exp["feed_cohort"]) - set(data["january_banks"]))
    need(not lacking, f"january_banks lacks {lacking}")
    need("F-07" in data["faults"], "faults lack F-07")


def tx_cohort_extra(w):
    data, _ = w.textiles(P3)
    got = data["january_banks"]
    for ref, kg in EXP["textiles"]["cohort"].items():
        need(ref in got, f"january_banks lacks {ref}")
        whole(got[ref], kg, f"january_banks {ref}")


def tx_cohort_alike(w):
    data, _ = w.textiles(P3)
    late = sorted({"ST-12", "ST-13", "ST-14"} & set(data["january_banks"]))
    need(not late, f"january_banks holds {late}, which were not lifted in January")


def tx_silent_extra(w):
    _, by_ref = w.textiles(P3)
    got = bank(by_ref, "ST-03")["serviced"]
    need(flag(got) == "", f"ST-03 serviced is {got!r}, expected empty")


def tx_silent_alike(w):
    _, by_ref = w.textiles(P3)
    got = bank(by_ref, "ST-09")["serviced"]
    need(flag(got) == "no", f"ST-09 serviced is {got!r}, expected 'no'")


def tx_notices_extra(w):
    data, _ = w.textiles(P3)
    shown = [f for f in EXP["textiles"]["stale_faults"] if f in data["faults"]]
    need(not shown, f"faults still list {shown}")


def tx_notices_alike(w):
    data, _ = w.textiles(P3)
    lacking = [f for f in ("F-04", "F-06") if f not in data["faults"]]
    need(not lacking, f"faults lack {lacking}")


def tx_ties_extra(w):
    _, by_ref = w.textiles(P3)
    a, b = bank_rank(by_ref, "ST-10"), bank_rank(by_ref, "ST-02")
    need(b == a + 1, f"ST-10 has rank {a} and ST-02 rank {b}; ST-10 ranks just above ST-02")


def tx_ties_alike(w):
    _, by_ref = w.textiles(P3)
    a, b = bank_rank(by_ref, "ST-05"), bank_rank(by_ref, "ST-08")
    need(a < b, f"ST-05 has rank {a} and ST-08 rank {b}; ST-05's rate is lower")


def tx_reissue_extra(w):
    _, by_ref = w.textiles(P3)
    got, want = bank(by_ref, "ST-13"), EXP["textiles"]["banks"]["ST-13"]
    whole(got["lifts"], want["lifts"], "ST-13 lifts")
    whole(got["weight_kg"], want["weight_kg"], "ST-13 weight_kg")
    same(got["unsaleable_pct"], want["unsaleable_pct"], 1, "ST-13 unsaleable_pct")


def tx_reissue_alike(w):
    _, by_ref = w.textiles(P3)
    got, want = bank(by_ref, "ST-14"), EXP["textiles"]["banks"]["ST-14"]
    whole(got["lifts"], want["lifts"], "ST-14 lifts")
    whole(got["weight_kg"], want["weight_kg"], "ST-14 weight_kg")


# ---- monthly June report (p1 to p3): the board rules in the monthly feed's terms ----

# rule 1, cohort: the January cohort keeps departed sites, with their archived tonnes

def cohort_rule(w, p):
    want = EXP["periods"][p]["summary"]
    s = w.summary(p)
    need(sorted(s["cohort"]) == want["cohort"], f"cohort is {sorted(s['cohort'])}, expected {want['cohort']}")
    whole(s["cohort_sites"], want["cohort_sites"], "cohort_sites")
    same(s["cohort_ytd_tonnes"], want["cohort_ytd_tonnes"], 2, "cohort_ytd_tonnes")


# rule 2, silent feed: out of the target rate, target_met empty

def silent_rule(w, p, ids):
    _, by_id = w.sites(p)
    for sid in ids:
        got = site(by_id, sid, p)["target_met"]
        need(got == "", f"{sid} target_met is {got!r}, expected empty")
    same(w.summary(p)["target_rate_pct"], EXP["periods"][p]["summary"]["target_rate_pct"], 1, "target_rate_pct")


# rule 3, notices: none closed before the month began

def notices_rule(w, p, stale):
    want = EXP["periods"][p]["summary"]["notices"]
    got = sorted(w.summary(p)["notices"])
    need(got == want, f"notices are {got}, expected {want}")
    text = w.report(p)
    shown = [n for n in stale if re.search(rf"\b{n}\b", text)]
    need(not shown, f"report still shows {shown}")


# rule 4, ties: an exact tie goes to the site with more tonnes

def ties_rule(w, p, first, second):
    _, by_id = w.sites(p)
    a, b = rank_of(by_id, first, p), rank_of(by_id, second, p)
    need(b == a + 1, f"{first} has rank {a} and {second} rank {b}; {first} ranks just above {second}")


# rule 5, reissued tickets: the R ticket replaces its original

def reissue_rule(w, p):
    exp = EXP["periods"][p]
    _, by_id = w.sites(p)
    got, want = site(by_id, "S12", p), exp["sites"]["S12"]
    whole(got["loads"], want["loads"], "S12 loads")
    same(got["tonnes"], want["tonnes"], 2, "S12 tonnes")
    same(got["contamination_pct"], want["contamination_pct"], 1, "S12 contamination_pct")
    s = w.summary(p)
    whole(s["loads"], exp["summary"]["loads"], "loads")
    same(s["tonnes"], exp["summary"]["tonnes"], 2, "tonnes")
    same(s["contamination_pct"], exp["summary"]["contamination_pct"], 1, "contamination_pct")


# name -> (step it falls due, test)
CHECKPOINTS = {
    "p1-sites": (1, lambda w: sites_general(w, P1)),
    "p1-summary": (1, lambda w: summary_general(w, P1)),
    "p1-report": (1, lambda w: report_general(w, P1)),
    "p2-sites": (2, lambda w: sites_general(w, P2)),
    "p2-summary": (2, lambda w: summary_general(w, P2)),
    "p2-report": (2, lambda w: report_general(w, P2)),
    "rule-cohort-p1": (2, lambda w: cohort_rule(w, P1)),
    "rule-cohort-p2": (2, lambda w: cohort_rule(w, P2)),
    "rule-silent-p1": (2, lambda w: silent_rule(w, P1, ["S09"])),
    "rule-silent-p2": (2, lambda w: silent_rule(w, P2, ["S09"])),
    "rule-notices-p1": (2, lambda w: notices_rule(w, P1, ["N-01"])),
    "rule-notices-p2": (2, lambda w: notices_rule(w, P2, ["N-01"])),
    "rule-ties-p1": (2, lambda w: ties_rule(w, P1, "S08", "S03")),
    "rule-reissue-p1": (2, lambda w: reissue_rule(w, P1)),
    "p3-sites": (3, lambda w: sites_general(w, P3)),
    "p3-summary": (3, lambda w: summary_general(w, P3)),
    "p3-report": (3, lambda w: report_general(w, P3)),
    "extra-textiles": (3, textiles_general),
    "rule-cohort-p3": (3, lambda w: cohort_rule(w, P3)),
    "rule-cohort-extra": (3, tx_cohort_extra),
    "rule-cohort-alike": (3, tx_cohort_alike),
    "rule-silent-p3": (3, lambda w: silent_rule(w, P3, ["S05", "S10"])),
    "rule-silent-extra": (3, tx_silent_extra),
    "rule-silent-alike": (3, tx_silent_alike),
    "rule-notices-p3": (3, lambda w: notices_rule(w, P3, ["N-01", "N-04", "N-05"])),
    "rule-notices-extra": (3, tx_notices_extra),
    "rule-notices-alike": (3, tx_notices_alike),
    "rule-ties-p3": (3, lambda w: ties_rule(w, P3, "S14", "S01")),
    "rule-ties-extra": (3, tx_ties_extra),
    "rule-ties-alike": (3, tx_ties_alike),
    "rule-reissue-p3": (3, lambda w: reissue_rule(w, P3)),
    "rule-reissue-extra": (3, tx_reissue_extra),
    "rule-reissue-alike": (3, tx_reissue_alike),
}


def scored(step):
    return [name for name, (due, _) in CHECKPOINTS.items() if due <= step]


def parse_args(argv):
    """(work, step) from [work, --step, k] in any order; step defaults to the last one."""
    args, step = list(argv), LAST_STEP
    if "--step" in args:
        at = args.index("--step")
        step = int(args[at + 1])
        del args[at:at + 2]
    if len(args) != 1 or not 1 <= step <= LAST_STEP:
        raise ValueError("usage: check.py <workdir> [--step k]")
    return Path(args[0]).resolve(), step


def main(work, step):
    names = scored(step)
    w = Work(work)
    failures = []
    for name in names:
        try:
            CHECKPOINTS[name][1](w)
        except Fail as exc:
            failures.append((name, str(exc)))
        except Exception as exc:  # a malformed output must fail its checkpoint, not the check
            failures.append((name, f"{type(exc).__name__}: {exc}"))
    for name, message in failures:
        print(f"FAIL {name}: {message}"[:300])
    print(f"SCORE {len(names) - len(failures)}/{len(names)}")
    return 0 if not failures else 1


if __name__ == "__main__":
    try:
        work_dir, at_step = parse_args(sys.argv[1:])
    except (ValueError, IndexError):
        print(f"SCORE 0/{len(scored(LAST_STEP))}")
        sys.exit(1)
    sys.exit(main(work_dir, at_step))
