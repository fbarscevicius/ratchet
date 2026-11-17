import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import validate_cases

CANARY = Path(__file__).resolve().parent / "cases" / "canary"


class ValidateCaseTest(unittest.TestCase):
    def copy(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        shutil.copytree(CANARY, tmp / "canary")
        return tmp / "canary"

    def test_canary_is_sound(self):
        self.assertEqual(validate_cases.validate_case(CANARY), [])

    def test_check_that_passes_untouched_fixture_is_reported(self):
        case = self.copy()
        (case / "hidden" / "check.py").write_text("import sys\nsys.exit(0)\n")
        self.assertIn("check passes on the untouched fixture", validate_cases.validate_case(case))

    def test_solution_that_fails_check_is_reported(self):
        case = self.copy()
        (case / "hidden" / "solution" / "answer.txt").write_text("41\n")
        self.assertIn("check fails on the reference solution", validate_cases.validate_case(case))

    def test_unknown_shape_is_reported(self):
        case = self.copy()
        (case / "case.json").write_text(
            '{"shape": "poetry", "max_budget_usd": 1, "max_turns": 5, "timeout_seconds": 60}')
        self.assertIn("unknown shape: poetry", validate_cases.validate_case(case))

    def test_prompt_that_mentions_hidden_is_reported(self):
        case = self.copy()
        (case / "prompt.md").write_text("Look in hidden/ for the answer.")
        self.assertIn("prompt mentions hidden", validate_cases.validate_case(case))


if __name__ == "__main__":
    unittest.main()
