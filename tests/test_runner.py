import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import runner

CANARY = Path(__file__).resolve().parent / "cases" / "canary"
ISOLATION = {"flags": ["--strict-mcp-config"], "env": {}}


def session_json(**overrides):
    base = {"total_cost_usd": 0.12, "num_turns": 3, "is_error": False}
    return json.dumps({**base, **overrides})


class BuildCommandTest(unittest.TestCase):
    def test_plain_arm_has_caps_and_no_plugin(self):
        case = runner.load_case(CANARY)
        cmd = runner.build_command(case, "fable", "medium", None, ["--strict-mcp-config"])
        self.assertEqual(cmd[:2], ["claude", "-p"])
        self.assertEqual(cmd[cmd.index("--max-budget-usd") + 1], "0.5")
        self.assertEqual(cmd[cmd.index("--max-turns") + 1], "5")
        self.assertIn("--strict-mcp-config", cmd)
        self.assertNotIn("--plugin-dir", cmd)

    def test_plugin_arm_adds_plugin_dir(self):
        case = runner.load_case(CANARY)
        cmd = runner.build_command(case, "fable", "medium", Path("/x"), [])
        self.assertEqual(cmd[cmd.index("--plugin-dir") + 1], "/x")


class RunOnceTest(unittest.TestCase):
    def run_with(self, launch):
        case = runner.load_case(CANARY)
        return runner.run_once(case, 0, "plain", "fable", "medium", None, ISOLATION, launch=launch)

    def test_session_that_writes_the_answer_passes(self):
        def launch(cmd, cwd, **kwargs):
            (Path(cwd) / "answer.txt").write_text("42\n")
            return subprocess.CompletedProcess(cmd, 0, stdout=session_json(), stderr="")

        row = self.run_with(launch)
        self.assertTrue(row["passed"])
        self.assertEqual(row["cost_usd"], 0.12)
        self.assertEqual(row["num_turns"], 3)
        self.assertIsNone(row["error"])

    def test_session_that_does_nothing_fails_with_reason(self):
        def launch(cmd, cwd, **kwargs):
            return subprocess.CompletedProcess(cmd, 0, stdout=session_json(), stderr="")

        row = self.run_with(launch)
        self.assertFalse(row["passed"])
        self.assertIn("answer.txt", row["check_output"])

    def test_session_cannot_see_hidden_files(self):
        seen = {}

        def launch(cmd, cwd, **kwargs):
            seen["files"] = sorted(p.name for p in Path(cwd).rglob("*"))
            return subprocess.CompletedProcess(cmd, 0, stdout=session_json(), stderr="")

        self.run_with(launch)
        self.assertEqual(seen["files"], ["README.md"])

    def test_timeout_is_recorded_and_still_checked(self):
        def launch(cmd, cwd, **kwargs):
            raise subprocess.TimeoutExpired(cmd, 1)

        row = self.run_with(launch)
        self.assertEqual(row["error"], "timeout")
        self.assertIsNone(row["cost_usd"])
        self.assertFalse(row["passed"])

    def test_unparseable_output_is_an_error(self):
        def launch(cmd, cwd, **kwargs):
            return subprocess.CompletedProcess(cmd, 1, stdout="not json", stderr="boom")

        row = self.run_with(launch)
        self.assertEqual(row["error"], "unparseable_output")


class KeepDirTest(unittest.TestCase):
    def run_kept(self, writes_answer, keep_dir, result="all done"):
        def launch(cmd, cwd, **kwargs):
            (Path(cwd) / "scratch.txt").write_text("work\n")
            if writes_answer:
                (Path(cwd) / "answer.txt").write_text("42\n")
            return subprocess.CompletedProcess(
                cmd, 0, stdout=session_json(result=result), stderr="")

        case = runner.load_case(CANARY)
        return runner.run_once(case, 2, "plain", "fable", "medium", None, ISOLATION,
                               launch=launch, keep_dir=keep_dir)

    def test_failing_run_keeps_work_dir_and_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            keep = Path(tmp) / "artifacts"
            stale = keep / "canary-run2"
            stale.mkdir(parents=True)
            (stale / "old.txt").write_text("old")
            row = self.run_kept(False, keep)
            self.assertEqual(row["kept"], str(stale))
            self.assertEqual((stale / "scratch.txt").read_text(), "work\n")
            self.assertEqual((stale / "_session_result.txt").read_text(), "all done")
            self.assertIn("answer.txt", (stale / "_check_output.txt").read_text())
            self.assertFalse((stale / "old.txt").exists())

    def test_passing_run_keeps_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            keep = Path(tmp) / "artifacts"
            row = self.run_kept(True, keep)
            self.assertTrue(row["passed"])
            self.assertIsNone(row["kept"])
            self.assertFalse(keep.exists())

    def test_failing_run_without_keep_dir_keeps_nothing(self):
        row = self.run_kept(False, None)
        self.assertFalse(row["passed"])
        self.assertIsNone(row["kept"])


class CheckHandlingTest(unittest.TestCase):
    def run_with_check(self, check_source, stdout=None):
        with tempfile.TemporaryDirectory() as tmp:
            case_dir = Path(tmp) / "canary"
            shutil.copytree(CANARY, case_dir)
            (case_dir / "hidden" / "check.py").write_text(check_source)
            case = runner.load_case(case_dir)

            def launch(cmd, cwd, **kwargs):
                return subprocess.CompletedProcess(
                    cmd, 0, stdout=session_json() if stdout is None else stdout, stderr="")

            return runner.run_once(case, 0, "plain", "fable", "medium", None, ISOLATION, launch=launch)

    def test_hung_check_is_recorded_as_timeout(self):
        with mock.patch.object(runner, "CHECK_TIMEOUT_SECONDS", 0.5):
            row = self.run_with_check("import time\ntime.sleep(10)\n")
        self.assertFalse(row["passed"])
        self.assertEqual(row["check_output"], "check_timeout")

    def test_check_exiting_with_other_code_is_broken(self):
        row = self.run_with_check("import sys\nsys.stderr.write('x' * 400 + 'END')\nsys.exit(2)\n")
        self.assertFalse(row["passed"])
        self.assertTrue(row["check_output"].startswith("check_error: "))
        self.assertTrue(row["check_output"].endswith("END"))
        self.assertEqual(len(row["check_output"]), len("check_error: ") + 300)

    def test_check_crashing_with_traceback_is_broken(self):
        row = self.run_with_check("raise ValueError('kaboom')\n")
        self.assertFalse(row["passed"])
        self.assertTrue(row["check_output"].startswith("check_error: "))
        self.assertIn("kaboom", row["check_output"])

    def test_clean_exit_1_is_a_plain_failure(self):
        row = self.run_with_check("print('nope')\nimport sys\nsys.exit(1)\n")
        self.assertFalse(row["passed"])
        self.assertEqual(row["check_output"], "nope")

    def test_non_object_json_is_unparseable(self):
        for out in ("null", "[1, 2]"):
            with self.subTest(out=out):
                row = self.run_with_check("import sys\nsys.exit(1)\n", stdout=out)
                self.assertEqual(row["error"], "unparseable_output")
                self.assertIsNone(row["cost_usd"])

    def test_exit_0_records_full_score_regardless_of_line(self):
        row = self.run_with_check("print('SCORE 3/10')\n")
        self.assertEqual(row["score"], 1.0)

    def test_failing_exit_records_fraction_from_line(self):
        row = self.run_with_check("print('SCORE 3/4')\nimport sys\nsys.exit(1)\n")
        self.assertEqual(row["score"], 0.75)

    def test_failing_exit_with_full_line_is_zero(self):
        row = self.run_with_check("print('SCORE 4/4')\nimport sys\nsys.exit(1)\n")
        self.assertEqual(row["score"], 0.0)

    def test_broken_check_scores_zero(self):
        row = self.run_with_check("print('SCORE 3/4')\nraise ValueError('x')\n")
        self.assertEqual(row["score"], 0.0)

    def test_check_timeout_scores_zero(self):
        with mock.patch.object(runner, "CHECK_TIMEOUT_SECONDS", 0.5):
            row = self.run_with_check("import time\ntime.sleep(10)\n")
        self.assertEqual(row["score"], 0.0)


class ParseScoreTest(unittest.TestCase):
    def test_last_valid_score_line_wins(self):
        self.assertEqual(runner.parse_score("SCORE 1/4\nnoise\n  SCORE 23/26  \n", True), 23 / 26)

    def test_missing_or_invalid_line_falls_back_to_passed(self):
        for out in ("", "SCORE 3/0", "SCORE 5/4", "see SCORE 1/2 here", "SCORE 1/2 extra"):
            with self.subTest(out=out):
                self.assertEqual(runner.parse_score(out, True), 1.0)
                self.assertEqual(runner.parse_score(out, False), 0.0)


class LoadCasesTest(unittest.TestCase):
    def test_directory_without_case_json_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(CANARY, root / "canary")
            (root / "half-made").mkdir()
            cases = runner.load_cases(root, "*")
        self.assertEqual([c["name"] for c in cases], ["canary"])


class PrepareOutputTest(unittest.TestCase):
    def test_existing_results_file_exits_with_code_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "results" / "label.jsonl"
            out.parent.mkdir()
            out.write_text("{}\n")
            with self.assertRaises(SystemExit) as ctx:
                runner.prepare_output(out)
            self.assertEqual(ctx.exception.code, 1)
            self.assertEqual(out.read_text(), "{}\n")

    def test_new_results_file_creates_parent_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "results" / "label.jsonl"
            runner.prepare_output(out)
            self.assertTrue(out.parent.is_dir())


class ChargeTest(unittest.TestCase):
    def test_unknown_cost_is_charged_at_the_case_cap(self):
        case = runner.load_case(CANARY)
        self.assertEqual(runner.charge({"cost_usd": None}, case), 0.5)
        self.assertEqual(runner.charge({"cost_usd": 0.2}, case), 0.2)


if __name__ == "__main__":
    unittest.main()
