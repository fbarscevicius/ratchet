import io
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import runner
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
        (case / "prompt.md").write_text("Look in the hidden/ directory for the answer.")
        self.assertIn("prompt mentions hidden", validate_cases.validate_case(case))

    def test_prompt_with_the_words_hidden_tests_is_accepted(self):
        case = self.copy()
        (case / "prompt.md").write_text("Hidden tests cover the behaviours described here.")
        self.assertNotIn("prompt mentions hidden", validate_cases.validate_case(case))

    def problems_with_check(self, source):
        case = self.copy()
        (case / "hidden" / "check.py").write_text(source)
        return validate_cases.validate_case(case)

    def test_check_that_crashes_on_fixture_is_broken(self):
        problems = self.problems_with_check("raise RuntimeError('boom')\n")
        self.assertTrue(any(p.startswith("check is broken on the untouched fixture:") and "boom" in p
                            for p in problems), problems)

    def test_check_with_odd_exit_code_on_fixture_is_broken(self):
        problems = self.problems_with_check("import sys\nsys.exit(2)\n")
        self.assertIn("check is broken on the untouched fixture: rc=2", problems)

    def test_traceback_text_on_stderr_with_exit_1_is_a_plain_failure(self):
        src = ("import sys\nfrom pathlib import Path\n"
               "if (Path(sys.argv[1]) / 'answer.txt').exists():\n    sys.exit(0)\n"
               "sys.stderr.write('Traceback (most recent call last):\\n')\nsys.exit(1)\n")
        self.assertEqual(self.problems_with_check(src), [])

    def test_unreadable_score_line_is_reported(self):
        sources = {
            "fixture": ("import sys\nfrom pathlib import Path\n"
                        "if (Path(sys.argv[1]) / 'answer.txt').exists():\n    sys.exit(0)\n"
                        "print('SCORE three/4')\nsys.exit(1)\n"),
            "solution": ("import sys\nfrom pathlib import Path\n"
                         "if (Path(sys.argv[1]) / 'answer.txt').exists():\n"
                         "    print('SCORE 5/4')\n    print('ok')\n    sys.exit(0)\n"
                         "sys.exit(1)\n"),
        }
        for where, src in sources.items():
            with self.subTest(where=where):
                self.assertIn("check prints an unreadable SCORE line", self.problems_with_check(src))

    def test_fractional_max_turns_is_reported(self):
        case = self.copy()
        (case / "case.json").write_text(
            '{"shape": "code", "max_budget_usd": 1, "max_turns": 2.5, "timeout_seconds": 60}')
        self.assertIn("max_turns must be an integer", validate_cases.validate_case(case))

    def test_check_that_crashes_on_solution_is_broken(self):
        src = ("import sys\nfrom pathlib import Path\n"
               "if (Path(sys.argv[1]) / 'answer.txt').exists():\n    raise RuntimeError('boom')\n"
               "sys.exit(1)\n")
        problems = self.problems_with_check(src)
        self.assertTrue(any(p.startswith("check is broken on the reference solution:") for p in problems))
        self.assertNotIn("check fails on the reference solution", problems)

    def test_check_timeout_is_broken(self):
        with mock.patch.object(runner, "CHECK_TIMEOUT_SECONDS", 1):
            problems = self.problems_with_check("import time\ntime.sleep(5)\n")
        self.assertIn("check is broken on the untouched fixture: timeout", problems)

    def test_invalid_json_is_reported(self):
        case = self.copy()
        (case / "case.json").write_text("{not json")
        self.assertEqual(validate_cases.validate_case(case), ["case.json is not valid JSON"])

    def test_non_positive_limits_are_reported(self):
        case = self.copy()
        (case / "case.json").write_text(
            '{"shape": "code", "max_budget_usd": 0, "max_turns": "5", "timeout_seconds": -1}')
        problems = validate_cases.validate_case(case)
        for key in ("max_budget_usd", "max_turns", "timeout_seconds"):
            self.assertIn(f"{key} must be a positive number", problems)

    def test_nan_budget_is_reported(self):
        case = self.copy()
        (case / "case.json").write_text(
            '{"shape": "code", "max_budget_usd": NaN, "max_turns": 5, "timeout_seconds": 60}')
        self.assertIn("max_budget_usd must be a positive number", validate_cases.validate_case(case))

    def test_infinite_timeout_is_reported(self):
        case = self.copy()
        (case / "case.json").write_text(
            '{"shape": "code", "max_budget_usd": 1, "max_turns": 5, "timeout_seconds": 1e999}')
        self.assertIn("timeout_seconds must be a positive number", validate_cases.validate_case(case))

    def test_fixture_that_is_a_file_is_reported(self):
        case = self.copy()
        shutil.rmtree(case / "fixture")
        (case / "fixture").write_text("x")
        self.assertIn("fixture is not a directory", validate_cases.validate_case(case))

    def test_solution_that_is_a_file_is_reported(self):
        case = self.copy()
        shutil.rmtree(case / "hidden" / "solution")
        (case / "hidden" / "solution").write_text("x")
        self.assertIn("hidden/solution is not a directory", validate_cases.validate_case(case))


SEQUENCE_CHECK = """import sys
from pathlib import Path
work = Path(sys.argv[1])
step = int(sys.argv[sys.argv.index("--step") + 1])
fails = [k for k in range(1, step + 1)
         if not (work / f"notes-{k}.txt").exists() or not (work / f"answer-{k}.txt").exists()]
for k in fails:
    print(f"FAIL r{k}: missing")
print(f"SCORE {step - len(fails)}/{step}")
sys.exit(1 if fails else 0)
"""


class SequenceCaseTest(unittest.TestCase):
    def make(self):
        """Two steps: steps/<k> brings notes-<k>.txt, hidden/solution/step-<k> brings answer-<k>.txt."""
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        case = tmp / "seq"
        shutil.copytree(CANARY, case)
        (case / "prompt.md").unlink()
        shutil.rmtree(case / "hidden" / "solution")
        (case / "case.json").write_text(
            '{"shape": "code", "max_budget_usd": 1, "max_turns": 5, "timeout_seconds": 60,'
            ' "prompts": ["prompt-1.md", "prompt-2.md"]}')
        (case / "hidden" / "check.py").write_text(SEQUENCE_CHECK)
        (case / "fixture" / "notes-1.txt").write_text("")
        for k in (1, 2):
            (case / f"prompt-{k}.md").write_text(f"release {k}")
            (case / "hidden" / "solution" / f"step-{k}").mkdir(parents=True)
            (case / "hidden" / "solution" / f"step-{k}" / f"answer-{k}.txt").write_text("")
        (case / "steps" / "2").mkdir(parents=True)
        (case / "steps" / "2" / "notes-2.txt").write_text("")
        return case

    def test_sound_sequence_case_is_accepted(self):
        self.assertEqual(validate_cases.validate_case(self.make()), [])

    def test_solution_failing_at_a_later_step_is_reported(self):
        case = self.make()
        shutil.rmtree(case / "steps")
        self.assertIn("check fails on the reference solution at step 2", validate_cases.validate_case(case))

    def test_missing_prompt_file_is_reported(self):
        case = self.make()
        (case / "prompt-2.md").unlink()
        self.assertEqual(validate_cases.validate_case(case), ["missing prompt-2.md"])


class MainTest(unittest.TestCase):
    def run_main(self, path):
        out = io.StringIO()
        with redirect_stdout(out), self.assertRaises(SystemExit) as ctx, \
                mock.patch.object(sys, "argv", ["validate_cases.py", str(path)]):
            validate_cases.main()
        return ctx.exception.code, out.getvalue()

    def test_missing_directory_exits_1_with_message(self):
        code, out = self.run_main(Path(tempfile.gettempdir()) / "ratchet-no-such-dir")
        self.assertEqual(code, 1)
        self.assertIn("not found", out)

    def test_empty_directory_exits_1_with_message(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        code, out = self.run_main(tmp)
        self.assertEqual(code, 1)
        self.assertIn("no cases", out)


if __name__ == "__main__":
    unittest.main()
