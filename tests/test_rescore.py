import io
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import rescore

CANARY = Path(__file__).resolve().parent / "cases" / "canary"


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() if p.is_file() else None for p in root.rglob("*")}


class RescoreTest(unittest.TestCase):
    def test_rescores_each_kept_run_without_changing_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            cases = tmp / "cases"
            shutil.copytree(CANARY, cases / "canary")
            shutil.copytree(CANARY, cases / "crashy")
            (cases / "crashy" / "hidden" / "check.py").write_text(
                "import sys\nfrom pathlib import Path\n"
                "(Path(sys.argv[1]) / 'scribble.txt').write_text('x')\nraise ValueError('x')\n")
            kept = tmp / "kept"
            for name, answer in (("canary-run0", "42\n"), ("canary-run1", "41\n"),
                                 ("crashy-run0", None), ("ghost-run2", None)):
                (kept / name).mkdir(parents=True)
                (kept / name / "_check_output.txt").write_text("old output")
                if answer:
                    (kept / name / "answer.txt").write_text(answer)
            before = snapshot(kept)
            out = io.StringIO()
            with redirect_stdout(out):
                rescore.main([str(kept), str(cases)])
            self.assertEqual(snapshot(kept), before)
        self.assertEqual(out.getvalue().splitlines(), [
            "canary-run0 pass",
            "canary-run1 fail answer.txt missing or not 42",
            "crashy-run0 broken",
            "ghost-run2 unknown case, skipped",
            "pass 1 fail 1 broken 1",
        ])


if __name__ == "__main__":
    unittest.main()
