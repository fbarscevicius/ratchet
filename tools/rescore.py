"""Re-run hidden checks on kept run directories and print each outcome."""
import argparse
import re
import shutil
import tempfile
from pathlib import Path

import runner


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kept_dir", type=Path)
    parser.add_argument("cases_dir", type=Path)
    args = parser.parse_args(argv)
    counts = {"pass": 0, "fail": 0, "broken": 0}
    for run_dir in sorted(d for d in args.kept_dir.iterdir() if d.is_dir()):
        match = re.fullmatch(r"(.+)-run\d+", run_dir.name)
        check = args.cases_dir / match[1] / "hidden" / "check.py" if match else None
        if check is None or not check.is_file():
            print(f"{run_dir.name} unknown case, skipped")
            continue
        # Checks may write into the directory they score, so they run on a copy.
        with tempfile.TemporaryDirectory(prefix="ratchet-rescore-") as tmp:
            work = Path(tmp) / "work"
            shutil.copytree(run_dir, work, symlinks=True)
            outcome, stdout, _ = runner.run_check(check, work)
        last = stdout.strip().splitlines()[-1] if stdout.strip() else ""
        print(f"{run_dir.name} {outcome} {last}".rstrip())
        counts[outcome] += 1
    print(" ".join(f"{name} {count}" for name, count in counts.items()))


if __name__ == "__main__":
    main()
