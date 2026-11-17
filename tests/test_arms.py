import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROCEDURE = (ROOT / "evals" / "arms" / "procedure.md").read_text().strip()


class ProcedureTest(unittest.TestCase):
    def test_verifier_and_selfcheck_carry_the_same_procedure(self):
        self.assertIn(PROCEDURE, (ROOT / "agents" / "verifier.md").read_text())
        self.assertIn(PROCEDURE, (ROOT / "evals" / "arms" / "selfcheck.md").read_text())

    def test_wrappers_hold_the_task_token(self):
        for name in ("selfcheck.md", "verify.md"):
            self.assertIn("{task}", (ROOT / "evals" / "arms" / name).read_text())


if __name__ == "__main__":
    unittest.main()
