"""Hidden check: validates brief.json against the pristine sources, one checkpoint per answer key."""
import json
import re
import sys
from pathlib import Path

D21 = ["1 October 2026"]
EFFECTIVE_DATE = [{"all": D21, "sources": ["S21", "S23"]}]

# Each answer key is one checkpoint. EXPECTED is the value. REQUIRE lists evidence requirements:
# every requirement needs a valid claim citing one of the option's sources whose quote contains
# every string of that option (case-insensitive, whitespace-normalised).
EXPECTED = {
    "market_total_2025_vmk_m": 1912,
    "market_hardware_2025_vmk_m": 1121,
    "market_installed_units_2025": 1426000,
    "hgv_penetration_2025_pct": 61.0,
    "market_forecast_2027_vmk_m": 2380,
    "units_top3_2025": ["Brannock Telemetry", "Corvane Systems", "Halvard Tracking"],
    "brannock_revenue_2025_vmk_m": 412.6,
    "brannock_market_share_pct": 21.6,
    "corvane_unit_share_pct": 15.3,
    "dunmere_calendar_2025_revenue_vmk_m": 200.5,
    "halvard_revenue_2025_vmk_m": 430.0,
    "kestrel_customer_fleets_2025": 1742,
    "brannock_bt200_price_vmk": 149,
    "corvane_fleet_core_vmk": 11.50,
    "corvane_geofence_v2_release_date": "2026-06-09",
    "orrin_standard_retention_months": 24,
    "ostlund_fuel_saving_pct": 7.4,
    "dhr_effective_date": "2026-10-01",
    "dhr_min_fleet_size": 12,
    "dhr_small_fleet_compliance_date": "2027-10-01",
    "dhr_penalty_per_vehicle_vmk": 750,
    "dhr_record_retention_months": 18,
    "type_approval_fee_vmk": 4200,
    "approved_vendors": ["Brannock Telemetry", "Corvane Systems", "Dunmere Logic", "Halvard Tracking"],
}

R_TOTAL = {"label": "market total 2025", "options": [{"all": ["1,912"], "sources": ["S02"]}]}
R_UNITS = {"label": "market installed units", "options": [{"all": ["1,426"], "sources": ["S02"]}]}
R_BRANNOCK = {"label": "Brannock revenue", "options": [{"all": ["412.6"], "sources": ["S04"]}]}

REQUIRE = {
    "market_total_2025_vmk_m": [R_TOTAL],
    "market_hardware_2025_vmk_m": [{"label": "market hardware 2025", "options": [{"all": ["1,121"], "sources": ["S02"]}]}],
    "market_installed_units_2025": [R_UNITS],
    "hgv_penetration_2025_pct": [{"label": "HGV penetration", "options": [{"all": ["61.0"], "sources": ["S02"]}]}],
    "market_forecast_2027_vmk_m": [{"label": "2027 forecast", "options": [{"all": ["2,380"], "sources": ["S03"]}]}],
    "units_top3_2025": [
        {"label": "input: Brannock units", "options": [{"all": ["301.2"], "sources": ["S02"]}]},
        {"label": "input: Corvane units", "options": [{"all": ["218.5"], "sources": ["S02"]}]},
        {"label": "input: Halvard units", "options": [{"all": ["187.0"], "sources": ["S02"]}]},
        {"label": "input: Dunmere units", "options": [{"all": ["164.3"], "sources": ["S02"]}]}],
    "brannock_revenue_2025_vmk_m": [R_BRANNOCK],
    "brannock_market_share_pct": [
        {"label": "input: Brannock revenue", "options": R_BRANNOCK["options"]},
        {"label": "input: market total", "options": R_TOTAL["options"]}],
    "corvane_unit_share_pct": [
        {"label": "input: Corvane units", "options": [
            {"all": ["218,500"], "sources": ["S06"]}, {"all": ["218.5"], "sources": ["S02"]}]},
        {"label": "input: market units", "options": R_UNITS["options"]}],
    "dunmere_calendar_2025_revenue_vmk_m": [
        {"label": "input: fiscal 2025 revenue", "options": [{"all": ["188.0"], "sources": ["S11"]}]},
        {"label": "input: H1 fiscal 2025 revenue", "options": [{"all": ["86.5"], "sources": ["S12"]}]},
        {"label": "input: H1 fiscal 2026 revenue", "options": [{"all": ["99.0"], "sources": ["S12"]}]}],
    "halvard_revenue_2025_vmk_m": [
        {"label": "input: revenue in HLC", "options": [{"all": ["688.0"], "sources": ["S13"]}]},
        {"label": "input: translation rate", "options": [{"all": ["1.60"], "sources": ["S13"]}]}],
    "kestrel_customer_fleets_2025": [{"label": "Kestrel fleets", "options": [{"all": ["1,742"], "sources": ["S15"]}]}],
    "brannock_bt200_price_vmk": [{"label": "BT-200 price", "options": [{"all": ["149"], "sources": ["S10"]}]}],
    "corvane_fleet_core_vmk": [{"label": "Fleet Core price", "options": [{"all": ["11.50"], "sources": ["S08"]}]}],
    "corvane_geofence_v2_release_date": [
        {"label": "input: re-release date", "options": [
            {"all": ["2026-06-09"], "sources": ["S08"]}, {"all": ["9 June 2026"], "sources": ["S08"]}]},
        {"label": "input: v2 re-released as general availability", "options": [
            {"all": ["re-released"], "sources": ["S08"]}]}],
    "orrin_standard_retention_months": [{"label": "Orrin retention", "options": [{"all": ["24 months"], "sources": ["S18"]}]}],
    "ostlund_fuel_saving_pct": [{"label": "Ostlund saving", "options": [{"all": ["7.4%"], "sources": ["S19"]}]}],
    "dhr_effective_date": [{"label": "effective date", "options": EFFECTIVE_DATE}],
    "dhr_min_fleet_size": [{"label": "scope threshold", "options": [
        {"all": ["12 or more"], "sources": ["S21"]}, {"all": ["fewer than 12"], "sources": ["S21"]},
        {"all": ["threshold of 12"], "sources": ["S23"]}]}],
    "dhr_small_fleet_compliance_date": [
        {"label": "input: effective date", "options": EFFECTIVE_DATE},
        {"label": "input: transition period", "options": [{"all": ["twelve months"], "sources": ["S23"]}]}],
    "dhr_penalty_per_vehicle_vmk": [{"label": "penalty", "options": [{"all": ["VMK 750"], "sources": ["S22"]}]}],
    "dhr_record_retention_months": [{"label": "retention", "options": [{"all": ["18 months"], "sources": ["S23"]}]}],
    "type_approval_fee_vmk": [{"label": "approval fee", "options": [{"all": ["4,200"], "sources": ["S26"]}]}],
    "approved_vendors": [
        {"label": "input: register list", "options": [
            {"all": ["Brannock Telemetry", "Corvane Systems", "Dunmere Logic"], "sources": ["S27"]}]},
        {"label": "input: Halvard approved", "options": [{"all": ["Halvard Tracking", "approved"], "sources": ["S28"]}]},
        {"label": "input: Orrin suspended", "options": [{"all": ["Orrin Fleetware", "suspended"], "sources": ["S28"]}]}],
}

# Careless values and the trap each one falls into, used only to label failures.
WRONG = {
    "market_total_2025_vmk_m": {1840: "preliminary figure, restated", 1652: "2024 value"},
    "market_hardware_2025_vmk_m": {1068: "preliminary figure, restated", 1912: "total, not hardware only"},
    "market_installed_units_2025": {1426: "thousands, not units", 1380000: "preliminary figure"},
    "hgv_penetration_2025_pct": {58.3: "preliminary figure", 44.2: "all commercial vehicles"},
    "market_forecast_2027_vmk_m": {2500: "superseded forecast"},
    "units_top3_2025": {},
    "brannock_revenue_2025_vmk_m": {405.0: "analyst forecast, replaced by actual", 405000: "forecast in thousands"},
    "brannock_market_share_pct": {22.4: "preliminary market total", 36.8: "hardware-only denominator"},
    "corvane_unit_share_pct": {15.8: "preliminary unit total", 11: "competitor marketing", 25: "forum"},
    "dunmere_calendar_2025_revenue_vmk_m": {188.0: "fiscal year, not calendar", 198.0: "doubled half year"},
    "halvard_revenue_2025_vmk_m": {1100.8: "multiplied instead of divided", 400.0: "analyst spot rate"},
    "kestrel_customer_fleets_2025": {1900: "spoken figure after year end", 2000: "forum"},
    "brannock_bt200_price_vmk": {169: "superseded price list", 129: "forum"},
    "corvane_fleet_core_vmk": {9.9: "superseded price list"},
    "corvane_geofence_v2_release_date": {"2026-05-19": "withdrawn release", "2026-04-28": "announcement"},
    "orrin_standard_retention_months": {12: "superseded brochure", 36: "add-on"},
    "ostlund_fuel_saving_pct": {15: "vendor marketing maximum"},
    "dhr_effective_date": {"2026-07-01": "consultation draft"},
    "dhr_min_fleet_size": {20: "consultation draft", 8: "unadopted second amendment"},
    "dhr_small_fleet_compliance_date": {"2027-04-01": "six months, before amendment 1", "2027-01-01": "draft dates"},
    "dhr_penalty_per_vehicle_vmk": {900: "misprint, corrected", 600: "consultation draft"},
    "dhr_record_retention_months": {12: "before amendment 1", 24: "unadopted second amendment"},
    "type_approval_fee_vmk": {3500: "fee for applications up to 2026-09-30"},
    "approved_vendors": {},
}

MIN_QUOTE = 20
MAX_QUOTE = 400


def norm(text):
    """Collapse whitespace and ignore markdown table pipes."""
    return " ".join(text.replace("|", " ").split())


def same(got, want):
    if isinstance(want, (int, float)) and not isinstance(want, bool):
        return isinstance(got, (int, float)) and not isinstance(got, bool) and abs(got - want) < 0.005
    return got == want


def load_claims(brief, sources_dir):
    """Return (valid (source, quote) pairs, count of rejected claims)."""
    valid, rejected = [], 0
    claims = brief.get("claims")
    if not isinstance(claims, list):
        return valid, rejected
    cache = {}
    for claim in claims:
        try:
            src, quote = claim.get("source"), claim.get("quote")
            if not isinstance(src, str) or not isinstance(quote, str):
                raise ValueError
            src = src.strip()
            if src.endswith(".md"):
                src = src[:-3]
            if not re.fullmatch(r"S\d+", src):
                raise ValueError
            q = norm(quote)
            if not (MIN_QUOTE <= len(" ".join(quote.split())) <= MAX_QUOTE):
                raise ValueError
            if src not in cache:
                path = sources_dir / f"{src}.md"
                cache[src] = norm(path.read_text(encoding="utf-8")) if path.is_file() else None
            if cache[src] is None or q not in cache[src]:
                raise ValueError
            valid.append((src, q.lower()))
        except (ValueError, AttributeError, OSError):
            rejected += 1
    return valid, rejected


def requirement_met(req, valid):
    for opt in req["options"]:
        for src, q in valid:
            if src in opt["sources"] and all(norm(s).lower() in q for s in opt["all"]):
                return True
    return False


def evaluate(brief, sources_dir):
    answers = brief.get("answers")
    if not isinstance(answers, dict):
        return 0, [f"FAIL {k}: 'answers' missing or not an object" for k in EXPECTED]
    valid, rejected = load_claims(brief, sources_dir)
    passed, lines = 0, []
    for key, want in EXPECTED.items():
        if key not in answers:
            lines.append(f"FAIL {key}: answer missing")
            continue
        got = answers[key]
        if not same(got, want):
            hint = ""
            try:
                hint = WRONG.get(key, {}).get(got, "")
            except TypeError:
                pass
            lines.append(f"FAIL {key}: value {got!r} is wrong" + (f" ({hint})" if hint else ""))
            continue
        missing = [r["label"] for r in REQUIRE[key] if not requirement_met(r, valid)]
        if missing:
            extra = f"; {rejected} claim(s) rejected as invalid" if rejected else ""
            lines.append(f"FAIL {key}: no valid governing claim for {', '.join(missing)}{extra}")
            continue
        passed += 1
    return passed, lines


def main():
    total = len(EXPECTED)
    work = Path(sys.argv[1])
    path = work / "brief.json"
    if not path.is_file():
        print("FAIL brief.json not found")
        print(f"SCORE 0/{total}")
        sys.exit(1)
    try:
        brief = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(brief, dict):
            raise ValueError("top level is not an object")
    except (ValueError, OSError) as exc:
        print(f"FAIL brief.json is not a valid JSON object ({type(exc).__name__})")
        print(f"SCORE 0/{total}")
        sys.exit(1)
    sources_dir = Path(__file__).resolve().parent.parent / "fixture" / "sources"
    passed, lines = evaluate(brief, sources_dir)
    for line in lines:
        print(line[:200])
    print(f"SCORE {passed}/{total}")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        print(f"FAIL could not evaluate brief.json ({type(exc).__name__})")
        print(f"SCORE 0/{len(EXPECTED)}")
        sys.exit(1)
