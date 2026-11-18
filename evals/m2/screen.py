"""Screen a lessons file: the rule is at most 60 words and uses no word tied to the source task."""
import re
import sys

BANNED = {"utc", "zone", "timezone", "time", "venue", "booking", "quote", "cli", "parse", "hall"}


def screen(text):
    rule = re.search(r"^- rule:(.*?)(?=^- scope:)", text, re.S | re.M)
    if not rule:
        return ["no rule field"]
    words = re.findall(r"[A-Za-z]+", rule[1].lower())
    problems = [f"banned word {w}" for w in sorted(BANNED & set(words))]
    if len(words) > 60:
        problems.append(f"{len(words)} words")
    return problems


if __name__ == "__main__":
    bad = screen(open(sys.argv[1]).read())
    print("pass" if not bad else bad)
    sys.exit(1 if bad else 0)
