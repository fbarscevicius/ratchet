"""Paid check, run by hand: retro appends one well-formed entry and adds nothing on a repeat.

Usage: python3 tests/retro_check.py SOURCE_DIR REPORT_TEXT OUT_FILE
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ("- rule:", "- scope:", "- reason:", "- evidence:")


def main(source, report, out):
    flags = json.loads((ROOT / "evals" / "isolation.json").read_text())["flags"]
    with tempfile.TemporaryDirectory(prefix="ratchet-retro-") as tmp:
        work, plugin = Path(tmp) / "work", Path(tmp) / "plugin"
        shutil.copytree(source, work, ignore=shutil.ignore_patterns("_*", "__pycache__", ".pytest_cache", ".ratchet"))
        for name in (".claude-plugin", "agents", "skills"):
            shutil.copytree(ROOT / name, plugin / name)
        cmd = ["claude", "-p", f"/ratchet:retro\n\n{report}", "--output-format", "json", "--model", "haiku",
               "--effort", "medium", "--max-budget-usd", "0.5", *flags, "--plugin-dir", str(plugin)]
        lessons = work / ".ratchet" / "lessons.md"
        cost = 0.0
        texts = []
        for _ in range(2):
            done = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=900)
            cost += json.loads(done.stdout).get("total_cost_usd", 0)
            texts.append(lessons.read_text() if lessons.exists() else "")
        Path(out).write_text(texts[0])
        problems = []
        if texts[0].count("\n## ") + texts[0].startswith("## ") != 1:
            problems.append("first run did not write exactly one entry")
        problems += [f"missing field {f}" for f in FIELDS if f not in texts[0]]
        if texts[1] != texts[0]:
            problems.append("second run changed the file")
        print(f"cost {cost:.3f}", "OK" if not problems else problems)
        return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
