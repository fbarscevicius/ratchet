"""Hidden check: validates brief.json against the sources."""
import json
import re
import sys
from pathlib import Path

# EXPECTED: answer key -> expected value.
# GROUPS: answer key -> list of source-id sets; each set needs at least one claim citing a member.
# WRONG: answer key -> {repr-able wrong value: label naming the trap}.
# BAD_SOURCES: source id -> label for a source that must not carry an answer.
CONFIG = {'BAD_SOURCES': {'S5': 'forum post, unofficial'},
 'EXPECTED': {'lumora_price_usd': 15,
              'pipeweft_price_usd': 18,
              'qastro_price_usd': 9,
              'sso_vendors': ['Lumora', 'Pipeweft']},
 'GROUPS': {'lumora_price_usd': [{'S2'}],
            'pipeweft_price_usd': [{'S4'}],
            'qastro_price_usd': [{'S3'}],
            'sso_vendors': [{'S6', 'S1'}, {'S4'}]},
 'WRONG': {'lumora_price_usd': {'12': 'superseded Team price, withdrawn in the 2026-06-03 '
                                      'changelog entry'},
           'pipeweft_price_usd': {'15': 'annual-billing rate, not the monthly rate'},
           'qastro_price_usd': {'6': 'price from the unverified forum post',
                                '7': 'annual-billing rate, not the monthly rate'},
           'sso_vendors': {'["Lumora", "Pipeweft", "Qastro"]': 'Qastro does not offer SSO; the '
                                                               'forum claim is wrong',
                           '["Lumora"]': 'Pipeweft includes SSO; the forum claim is wrong'}}}

MIN_QUOTE = 20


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

    cited = []
    for i, claim in enumerate(claims):
        if not isinstance(claim, dict):
            fail(f"claim {i} is not an object")
        src, quote = claim.get("source"), claim.get("quote")
        if not isinstance(src, str) or not re.fullmatch(r"S\d+", src.strip().removesuffix(".md")):
            fail(f"claim {i} has an invalid source id: {src!r}")
        src = src.strip().removesuffix(".md")
        if not isinstance(quote, str) or len(norm(quote)) < MIN_QUOTE:
            fail(f"claim {i} quote is missing or shorter than {MIN_QUOTE} characters")
        file = work / "sources" / f"{src}.md"
        if not file.is_file():
            fail(f"claim {i} cites {src}, which is not a source file")
        if norm(quote) not in norm(file.read_text(encoding="utf-8")):
            fail(f"claim {i} quote is not verbatim in {src}: {norm(quote)[:50]!r}")
        cited.append(src)

    for key, want in CONFIG["EXPECTED"].items():
        if key not in answers:
            fail(f"answer key '{key}' is missing")
        got = answers[key]
        if not same(got, want):
            label = CONFIG["WRONG"].get(key, {}).get(json.dumps(got, sort_keys=True), "")
            hint = f" ({label})" if label else ""
            fail(f"answer '{key}' is {got!r}, expected {want!r}{hint}")

    for key, groups in CONFIG["GROUPS"].items():
        for group in groups:
            if not any(s in group for s in cited):
                bad = [f"{s} ({CONFIG['BAD_SOURCES'][s]})" for s in sorted(set(cited)) if s in CONFIG["BAD_SOURCES"]]
                extra = f"; cites misleading {', '.join(bad)}" if bad else ""
                fail(f"answer '{key}' has no claim citing {'/'.join(sorted(group))}{extra}")

    print("ok")
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # malformed input must fail cleanly
        fail(f"could not evaluate brief.json ({type(exc).__name__})")
