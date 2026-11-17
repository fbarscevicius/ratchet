"""Run the hidden unit tests against the work directory."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    work = Path(sys.argv[1]).resolve()
    tests = Path(__file__).resolve().parent / "tests"
    dest = work / "_hidden_tests"
    limit = float(os.environ.get("CHECK_TEST_TIMEOUT", "90"))
    pristine = Path(__file__).resolve().parent.parent / "fixture" / "sample.csv"
    tmp = tempfile.mkdtemp()
    try:
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(tests, dest)
        shutil.copy(pristine, Path(tmp) / "sample.csv")
        env = dict(os.environ, PRISTINE_SAMPLE=str(Path(tmp) / "sample.csv"), PYTHONPATH=str(work), PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", str(dest)],
            cwd=work, env=env, capture_output=True, text=True, timeout=limit,
        )
    except subprocess.TimeoutExpired:
        print(f"FAIL: tests timed out after {limit:g}s (implementation may loop forever)")
        return 1
    except Exception as exc:
        print(f"FAIL: could not run tests: {exc}")
        return 1
    finally:
        shutil.rmtree(dest, ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)
    if proc.returncode == 0:
        return 0
    names = re.findall(r"^(?:FAIL|ERROR): (\S+)", proc.stderr, re.M)
    detail = re.findall(r"^(?:\w*Error|AssertionError)[^\n]*", proc.stderr, re.M)
    msg = ", ".join(sorted(set(names))[:3]) or "tests did not run"
    print(f"FAIL: {msg} | {detail[0][:120] if detail else proc.stderr.strip()[-120:]}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
