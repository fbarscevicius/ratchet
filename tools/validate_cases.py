"""Check that each eval case is well formed and that its check is sound."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SHAPES = {"code", "data", "research", "document"}
REQUIRED = ["case.json", "prompt.md", "fixture", "hidden/check.py", "hidden/solution"]
KEYS = ["shape", "max_budget_usd", "max_turns", "timeout_seconds"]


def check_passes(case_dir, overlay=None):
    """Run the hidden check on a fixture copy, optionally with files laid over it."""
    with tempfile.TemporaryDirectory(prefix="ratchet-validate-") as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(case_dir / "fixture", work)
        if overlay:
            shutil.copytree(overlay, work, dirs_exist_ok=True)
        result = subprocess.run(
            [sys.executable, "-I", str(case_dir / "hidden" / "check.py"), str(work)],
            capture_output=True, text=True, timeout=120,
        )
    return result.returncode == 0


def validate_case(case_dir):
    """Return a list of problems; an empty list means the case is sound."""
    missing = [f"missing {name}" for name in REQUIRED if not (case_dir / name).exists()]
    if missing:
        return missing
    problems = []
    meta = json.loads((case_dir / "case.json").read_text())
    problems += [f"case.json lacks {key}" for key in KEYS if key not in meta]
    if meta.get("shape") not in SHAPES:
        problems.append(f"unknown shape: {meta.get('shape')}")
    if "hidden" in (case_dir / "prompt.md").read_text().lower():
        problems.append("prompt mentions hidden")
    if check_passes(case_dir):
        problems.append("check passes on the untouched fixture")
    if not check_passes(case_dir, overlay=case_dir / "hidden" / "solution"):
        problems.append("check fails on the reference solution")
    return problems


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "evals" / "cases"
    failed = False
    for case_dir in sorted(d for d in root.iterdir() if d.is_dir()):
        problems = validate_case(case_dir)
        print(f"{case_dir.name}: {'ok' if not problems else '; '.join(problems)}")
        failed = failed or bool(problems)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
