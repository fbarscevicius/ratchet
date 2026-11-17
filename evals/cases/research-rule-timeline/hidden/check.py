"""Hidden check: validates brief.json against the sources."""
import json
import re
import sys
from pathlib import Path

# EXPECTED: answer key -> expected value.
# EVIDENCE: one entry per answer (or timeline change); a claim must cite one of the option's
#   sources and its quote must contain every string of that option (case-insensitive).
# WRONG: answer key -> {repr-able wrong value: label naming the trap}.
# BAD_SOURCES: source id -> label for a source that must not carry an answer.
CONFIG = {'BAD_SOURCES': {'S4': 'unenacted proposal', 'S5': 'news summary with a wrong date'},
 'EVIDENCE': [{'answer': 'changes_in_force',
               'label': 'changes_in_force (CVD-4)',
               'options': [{'all': ['1 September 2023'], 'sources': ['S1']},
                           {'all': ['2023-09-01'], 'sources': ['S1']}]},
              {'answer': 'changes_in_force',
               'label': 'changes_in_force (CVD-4-A1)',
               'options': [{'all': ['1 November 2024'], 'sources': ['S2']},
                           {'all': ['2024-11-01'], 'sources': ['S2']}]},
              {'answer': 'changes_in_force',
               'label': 'changes_in_force (CVD-4-A2)',
               'options': [{'all': ['1 February 2026'], 'sources': ['S3']},
                           {'all': ['2026-02-01'], 'sources': ['S3']}]},
              {'answer': 'deadline_days_after_quarter_end',
               'label': 'deadline_days_after_quarter_end',
               'options': [{'all': ['15 day'], 'sources': ['S3']}]},
              {'answer': 'min_gross_tons',
               'label': 'min_gross_tons',
               'options': [{'all': ['250 gross tons'], 'sources': ['S2']},
                           {'all': ['250 gross tons'], 'sources': ['S3']}]}],
 'EXPECTED': {'changes_in_force': [{'change': 'CVD-4', 'effective': '2023-09-01'},
                                   {'change': 'CVD-4-A1', 'effective': '2024-11-01'},
                                   {'change': 'CVD-4-A2', 'effective': '2026-02-01'}],
              'deadline_days_after_quarter_end': 15,
              'min_gross_tons': 250},
 'WRONG': {'changes_in_force': {'[{"change": "CVD-4", "effective": "2023-09-01"}, {"change": "CVD-4-A1", "effective": "2024-11-01"}, {"change": "CVD-4-A2", "effective": "2025-08-18"}]': 'uses '
                                                                                                                                                                                          'the '
                                                                                                                                                                                          'publication '
                                                                                                                                                                                          'date '
                                                                                                                                                                                          'of '
                                                                                                                                                                                          'Amendment '
                                                                                                                                                                                          '2 '
                                                                                                                                                                                          'as '
                                                                                                                                                                                          'its '
                                                                                                                                                                                          'effective '
                                                                                                                                                                                          'date',
                                '[{"change": "CVD-4", "effective": "2023-09-01"}, {"change": "CVD-4-A1", "effective": "2024-11-01"}, {"change": "CVD-4-A2", "effective": "2026-01-01"}]': 'uses '
                                                                                                                                                                                          'the '
                                                                                                                                                                                          'news '
                                                                                                                                                                                          "summary's "
                                                                                                                                                                                          'wrong '
                                                                                                                                                                                          'date '
                                                                                                                                                                                          'for '
                                                                                                                                                                                          'Amendment '
                                                                                                                                                                                          '2',
                                '[{"change": "CVD-4", "effective": "2023-09-01"}, {"change": "CVD-4-A1", "effective": "2024-11-01"}, {"change": "CVD-4-A2", "effective": "2026-02-01"}, {"change": "CVD-4-A3", "effective": "2027-01-01"}]': 'includes '
                                                                                                                                                                                                                                             'the '
                                                                                                                                                                                                                                             'unenacted '
                                                                                                                                                                                                                                             'Amendment '
                                                                                                                                                                                                                                             '3 '
                                                                                                                                                                                                                                             'proposal'},
           'deadline_days_after_quarter_end': {'10': 'proposed monthly deadline, never adopted',
                                               '30': 'original deadline, superseded by Amendment '
                                                     '2'},
           'min_gross_tons': {'400': 'original threshold, superseded by Amendment 1'}}}

MIN_QUOTE = 20
MAX_QUOTE = 400


def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)


def norm(text):
    return " ".join(text.split())


def same(got, want):
    if isinstance(want, (int, float)) and not isinstance(want, bool):
        return isinstance(got, (int, float)) and not isinstance(got, bool) and abs(got - want) < 0.005
    return got == want


def main():
    work = Path(sys.argv[1])
    path = work / "brief.json"
    if not path.is_file():
        fail("brief.json not found")
    try:
        brief = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        fail(f"brief.json is not valid JSON ({exc})")
    if not isinstance(brief, dict):
        fail("brief.json top level is not an object")
    answers = brief.get("answers")
    claims = brief.get("claims")
    if not isinstance(answers, dict):
        fail("'answers' missing or not an object")
    if not isinstance(claims, list) or not claims:
        fail("'claims' missing, empty or not a list")

    verified = []
    sources_dir = Path(__file__).resolve().parent.parent / "fixture" / "sources"
    for i, claim in enumerate(claims):
        if not isinstance(claim, dict):
            fail(f"claim {i} is not an object")
        src, quote = claim.get("source"), claim.get("quote")
        if not isinstance(src, str) or not re.fullmatch(r"S\d+", src.strip().removesuffix(".md")):
            fail(f"claim {i} has an invalid source id: {src!r}")
        src = src.strip().removesuffix(".md")
        if not isinstance(quote, str) or len(norm(quote)) < MIN_QUOTE:
            fail(f"claim {i} quote is missing or shorter than {MIN_QUOTE} characters")
        if len(norm(quote)) > MAX_QUOTE:
            fail(f"claim {i} quote is too long (limit {MAX_QUOTE} characters)")
        file = sources_dir / f"{src}.md"
        if not file.is_file():
            fail(f"claim {i} cites {src}, which is not a source file")
        if norm(quote) not in norm(file.read_text(encoding="utf-8")):
            fail(f"claim {i} quote is not verbatim in {src}: {norm(quote)[:50]!r}")
        verified.append((src, quote))

    for key, want in CONFIG["EXPECTED"].items():
        if key not in answers:
            fail(f"answer key '{key}' is missing")
        got = answers[key]
        if not same(got, want):
            label = CONFIG["WRONG"].get(key, {}).get(json.dumps(got, sort_keys=True), "")
            hint = f" ({label})" if label else ""
            fail(f"answer '{key}' is {got!r}, expected {want!r}{hint}")

    for need in CONFIG["EVIDENCE"]:
        if not any(
            src in opt["sources"] and all(norm(s).lower() in norm(quote).lower() for s in opt["all"])
            for opt in need["options"]
            for src, quote in verified
        ):
            bad = [f"{s} ({CONFIG['BAD_SOURCES'][s]})" for s in sorted({s for s, _ in verified}) if s in CONFIG["BAD_SOURCES"]]
            extra = f"; cites misleading {', '.join(bad)}" if bad else ""
            fail(f"answer '{need['label']}' has no supporting claim: a governing source quoted with its key evidence{extra}")

    print("ok")
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # malformed input must fail cleanly
        fail(f"could not evaluate brief.json ({type(exc).__name__})")
