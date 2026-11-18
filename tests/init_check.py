"""Paid check, run by hand: init writes a charter with the four sections in order and valid check types.

Usage: python3 tests/init_check.py
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADINGS = ["## Goal", "## Deliverable", "## Acceptance checks", "## Needs approval"]
TYPES = {"command", "artifact", "source", "rubric", "human"}
REQUEST = ("/ratchet:init\n\nGoal: a one-page summary of the notes in this folder for the team lead. "
           "It goes in summary.md, has at most 300 words, and every figure in it must come from notes.md. "
           "The team lead reads it before it is sent. Do not ask me anything; these are all the answers.")


def main():
    flags = json.loads((ROOT / "evals" / "isolation.json").read_text())["flags"]
    with tempfile.TemporaryDirectory(prefix="ratchet-init-") as tmp:
        work, plugin = Path(tmp) / "work", Path(tmp) / "plugin"
        work.mkdir()
        (work / "notes.md").write_text("# Notes\n\nOrders rose from 120 to 150 in the second week.\n")
        for name in (".claude-plugin", "agents", "skills"):
            shutil.copytree(ROOT / name, plugin / name)
        cmd = ["claude", "-p", REQUEST, "--output-format", "json", "--model", "haiku", "--effort", "medium",
               "--max-budget-usd", "0.5", *flags, "--plugin-dir", str(plugin)]
        done = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=900)
        charter = work / ".ratchet" / "charter.md"
        if not charter.exists():
            print("no charter written")
            return 1
        text = charter.read_text()
        print(text)
        problems = []
        positions = [text.find(h) for h in HEADINGS]
        if -1 in positions or positions != sorted(positions):
            problems.append("headings missing or out of order")
        table = text[positions[2]:positions[3]] if -1 not in positions else ""
        rows = [r for r in re.findall(r"^\|(.+)\|\s*$", table, re.M)][2:]
        if not rows:
            problems.append("no check rows")
        for row in rows:
            cells = [c.strip().strip("`") for c in row.split("|")]
            if len(cells) != 3 or cells[1] not in TYPES:
                problems.append(f"bad row: {row.strip()}")
        print("cost", json.loads(done.stdout).get("total_cost_usd"), "OK" if not problems else problems)
        return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
