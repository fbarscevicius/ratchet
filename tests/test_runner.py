import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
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

    def test_row_records_model_and_subagents(self):
        for stats, want in (({"by_type": {"ratchet:verifier": 1}}, {"ratchet:verifier": 1}),
                            ({"by_type": []}, {}), (None, {})):
            with self.subTest(stats=stats):
                def launch(cmd, cwd, **kwargs):
                    return subprocess.CompletedProcess(
                        cmd, 0, stdout=session_json(subagent_stats=stats), stderr="")

                row = self.run_with(launch)
                self.assertEqual(row["model"], "fable")
                self.assertEqual(row["subagents"], want)

    def test_session_error_takes_its_subtype(self):
        for extra, want in (({"subtype": "error_max_turns"}, "error_max_turns"), ({}, "session_error")):
            with self.subTest(want=want):
                def launch(cmd, cwd, **kwargs):
                    return subprocess.CompletedProcess(
                        cmd, 0, stdout=session_json(is_error=True, **extra), stderr="")

                self.assertEqual(self.run_with(launch)["error"], want)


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

    def keep_with(self, launch, keep_dir):
        case = runner.load_case(CANARY)
        return runner.run_once(case, 0, "plain", "fable", "medium", None, ISOLATION,
                               launch=launch, keep_dir=keep_dir)

    def test_dangling_link_is_kept_as_a_link(self):
        def launch(cmd, cwd, **kwargs):
            (Path(cwd) / "dangling").symlink_to(Path(cwd) / "missing")
            return subprocess.CompletedProcess(cmd, 0, stdout=session_json(), stderr="")

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "artifacts" / "canary-run0"
            row = self.keep_with(launch, Path(tmp) / "artifacts")
            self.assertEqual(row["kept"], str(dest))
            self.assertTrue((dest / "dangling").is_symlink())

    def test_failure_while_keeping_still_returns_the_row(self):
        def ok(cmd, cwd, **kwargs):
            return subprocess.CompletedProcess(cmd, 0, stdout=session_json(), stderr="")

        def hang(cmd, cwd, **kwargs):
            raise subprocess.TimeoutExpired(cmd, 1)

        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "artifacts"
            blocker.write_text("a file where the keep directory should be")
            for launch, prefix, cost in ((ok, "keep_failed: ", 0.12), (hang, "timeout; keep_failed: ", None)):
                with self.subTest(prefix=prefix):
                    row = self.keep_with(launch, blocker)
                    self.assertIsNone(row["kept"])
                    self.assertTrue(row["error"].startswith(prefix), row["error"])
                    self.assertEqual(row["cost_usd"], cost)

    def test_kept_run_copies_the_session_transcript(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(runner, "PROJECTS", Path(tmp) / "projects"):
            def launch(cmd, cwd, **kwargs):
                project = runner.PROJECTS / re.sub(r"[^A-Za-z0-9]", "-", str(Path(cwd).resolve()))
                (project / "s1" / "subagents").mkdir(parents=True)
                (project / "s1.jsonl").write_text("main\n")
                (project / "s1" / "subagents" / "agent-x.jsonl").write_text("sub\n")
                return subprocess.CompletedProcess(cmd, 0, stdout=session_json(session_id="s1"), stderr="")

            row = self.keep_with(launch, Path(tmp) / "artifacts")
            transcript = Path(row["kept"]) / "_transcript"
            self.assertEqual((row["session_id"], row["effort"], row["transcript"]), ("s1", "medium", str(transcript)))
            self.assertEqual((transcript / "s1.jsonl").read_text(), "main\n")
            self.assertEqual((transcript / "s1" / "subagents" / "agent-x.jsonl").read_text(), "sub\n")

    def test_kept_run_without_transcript_records_null(self):
        def launch(cmd, cwd, **kwargs):
            return subprocess.CompletedProcess(cmd, 0, stdout=session_json(session_id="s2"), stderr="")

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(runner, "PROJECTS", Path(tmp) / "projects"):
            row = self.keep_with(launch, Path(tmp) / "artifacts")
        self.assertIsNotNone(row["kept"])
        self.assertIsNone(row["transcript"])
        self.assertIsNone(row["error"])

    def test_kept_output_files_do_not_write_through_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp) / "outside.txt"
            outside.write_text("untouched")

            def launch(cmd, cwd, **kwargs):
                for name in ("_check_output.txt", "_session_result.txt"):
                    (Path(cwd) / name).symlink_to(outside)
                return subprocess.CompletedProcess(
                    cmd, 0, stdout=session_json(result="all done"), stderr="")

            row = self.keep_with(launch, Path(tmp) / "artifacts")
            self.assertEqual(outside.read_text(), "untouched")
            self.assertEqual((Path(row["kept"]) / "_session_result.txt").read_text(), "all done")


class CheckHandlingTest(unittest.TestCase):
    def run_with_check(self, check_source, stdout=None, keep_dir=None):
        with tempfile.TemporaryDirectory() as tmp:
            case_dir = Path(tmp) / "canary"
            shutil.copytree(CANARY, case_dir)
            (case_dir / "hidden" / "check.py").write_text(check_source)
            case = runner.load_case(case_dir)

            def launch(cmd, cwd, **kwargs):
                return subprocess.CompletedProcess(
                    cmd, 0, stdout=session_json() if stdout is None else stdout, stderr="")

            return runner.run_once(case, 0, "plain", "fable", "medium", None, ISOLATION,
                                   launch=launch, keep_dir=keep_dir)

    def test_hung_check_is_recorded_as_timeout_and_scores_zero(self):
        with mock.patch.object(runner, "CHECK_TIMEOUT_SECONDS", 0.5):
            row = self.run_with_check("import time\ntime.sleep(10)\n")
        self.assertFalse(row["passed"])
        self.assertEqual(row["check_output"], "check_timeout")
        self.assertEqual(row["score"], 0.0)

    def test_check_exiting_with_other_code_is_broken(self):
        row = self.run_with_check("import sys\nsys.stderr.write('x' * 900 + 'END')\nsys.exit(2)\n")
        self.assertFalse(row["passed"])
        self.assertTrue(row["check_output"].startswith("check_error: rc=2: x"))
        self.assertTrue(row["check_output"].endswith("END"))
        self.assertEqual(len(row["check_output"]), len("check_error: rc=2: ") + runner.DETAIL_CHARS)

    def test_check_crashing_with_traceback_is_broken(self):
        row = self.run_with_check("raise ValueError('kaboom')\n")
        self.assertFalse(row["passed"])
        self.assertTrue(row["check_output"].startswith("check_error: rc=3: "))
        self.assertIn("kaboom", row["check_output"])

    def test_traceback_text_on_stderr_keeps_a_scored_failure(self):
        row = self.run_with_check(
            "import sys\nprint('SCORE 3/4')\n"
            "sys.stderr.write('Traceback (most recent call last):\\n  noise\\n')\nsys.exit(1)\n")
        self.assertEqual(row["check_output"], "SCORE 3/4")
        self.assertEqual(row["score"], 0.75)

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

    def test_score_line_that_is_not_last_is_ignored(self):
        row = self.run_with_check("print('SCORE 3/4')\nprint('FAIL after')\nimport sys\nsys.exit(1)\n")
        self.assertEqual(row["score"], 0.0)

    def test_failing_exit_with_full_line_is_zero(self):
        row = self.run_with_check("print('SCORE 4/4')\nimport sys\nsys.exit(1)\n")
        self.assertEqual(row["score"], 0.0)

    def test_broken_check_scores_zero(self):
        row = self.run_with_check("print('SCORE 3/4')\nraise ValueError('x')\n")
        self.assertEqual(row["score"], 0.0)

    def test_broken_or_hung_check_run_is_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.subTest("broken"):
                row = self.run_with_check("raise ValueError('x')\n", keep_dir=Path(tmp) / "a")
                self.assertEqual(row["kept"], str(Path(tmp) / "a" / "canary-run0"))
            with self.subTest("timeout"), mock.patch.object(runner, "CHECK_TIMEOUT_SECONDS", 0.5):
                row = self.run_with_check("import time\ntime.sleep(10)\n", keep_dir=Path(tmp) / "b")
                self.assertEqual(row["kept"], str(Path(tmp) / "b" / "canary-run0"))


class RunCheckTest(unittest.TestCase):
    def run_source(self, source):
        with tempfile.TemporaryDirectory() as tmp:
            check = Path(tmp) / "check.py"
            check.write_text(source)
            return runner.run_check(check, Path(tmp))

    def test_outcomes_follow_the_exit_code(self):
        cases = [
            ("import sys\nprint('fine')\nsys.exit(0)\n", "pass"),
            ("def f():\n    raise SystemExit(1)\nf()\n", "fail"),
            ("raise SystemExit(2)\n", "broken"),
            ("print('partial')\nraise KeyError('k')\n", "broken"),
        ]
        for source, want in cases:
            with self.subTest(want=want, source=source):
                self.assertEqual(self.run_source(source)[0], want)

    def test_crash_keeps_stdout_and_reports_exit_code_3(self):
        outcome, stdout, detail = self.run_source("print('partial')\nraise KeyError('k')\n")
        self.assertEqual((outcome, stdout), ("broken", "partial\n"))
        self.assertTrue(detail.startswith("rc=3: Traceback"), detail)
        self.assertIn("KeyError", detail)

    def test_check_sees_the_work_dir_as_its_first_argument(self):
        with tempfile.TemporaryDirectory() as tmp:
            check = Path(tmp) / "check.py"
            check.write_text("import sys\nprint(sys.argv[1])\nprint(__name__)\n")
            self.assertEqual(runner.run_check(check, Path(tmp) / "work")[1],
                             f"{Path(tmp) / 'work'}\n__main__\n")


class ParseScoreTest(unittest.TestCase):
    def test_final_non_blank_line_is_read(self):
        self.assertEqual(runner.parse_score("SCORE 1/4\nnoise\n  SCORE 23/26  \n\n"), 23 / 26)

    def test_missing_invalid_or_not_last_line_is_none(self):
        for out in ("", "SCORE 3/0", "SCORE 5/4", "see SCORE 1/2 here", "SCORE 1/2 extra", "SCORE 1/4\nnoise"):
            with self.subTest(out=out):
                self.assertIsNone(runner.parse_score(out))


class LoadCasesTest(unittest.TestCase):
    def test_directory_without_case_json_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(CANARY, root / "canary")
            (root / "half-made").mkdir()
            cases = runner.load_cases(root, "*")
        self.assertEqual([c["name"] for c in cases], ["canary"])


class ChargeTest(unittest.TestCase):
    def test_unknown_cost_is_charged_at_the_case_cap(self):
        case = runner.load_case(CANARY)
        self.assertEqual(runner.charge({"cost_usd": None}, case), 0.5)
        self.assertEqual(runner.charge({"cost_usd": 0.2}, case), 0.2)


SEQUENCE_CHECK = """import sys
from pathlib import Path
work = Path(sys.argv[1])
step = sys.argv[sys.argv.index("--step") + 1]
(work.parent / f"checked-{step}").write_text("")
fails = [n for n in "abcd" if not (work / n).exists()]
for n in fails:
    print(f"FAIL {n}: missing")
print(f"SCORE {4 - len(fails)}/4")
sys.exit(1 if fails else 0)
"""


def make_sequence_case(root):
    """A two-step case: steps/2 brings notes.txt; the check scores files a to d at each step."""
    case_dir = root / "seq"
    shutil.copytree(CANARY, case_dir)
    (case_dir / "prompt.md").unlink()
    meta = json.loads((case_dir / "case.json").read_text())
    (case_dir / "case.json").write_text(json.dumps({**meta, "prompts": ["prompt-1.md", "prompt-2.md"]}))
    (case_dir / "prompt-1.md").write_text("step one")
    (case_dir / "prompt-2.md").write_text("step two")
    (case_dir / "steps" / "2").mkdir(parents=True)
    (case_dir / "steps" / "2" / "notes.txt").write_text("release 2")
    (case_dir / "hidden" / "check.py").write_text(SEQUENCE_CHECK)
    return case_dir


class SequenceTest(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        self.tmp = tmp
        self.case = runner.load_case(make_sequence_case(tmp))
        self.seen = []

    def launch(self, cmd, cwd, **kwargs):
        """Step one writes a and b; step two removes a and writes c. Costs 0.1 and 0.2."""
        work = Path(cwd)
        prompt = cmd[2]
        self.seen.append((prompt, sorted(p.name for p in work.iterdir()),
                          sorted(p.name for p in work.parent.iterdir() if p.name.startswith("checked-"))))
        if prompt == "step one":
            for n in "ab":
                (work / n).write_text("")
            return subprocess.CompletedProcess(cmd, 0, stdout=session_json(
                total_cost_usd=0.1, session_id="s1", subagent_stats={"by_type": {"v": 1, "w": 2}}), stderr="")
        (work / "a").unlink(missing_ok=True)
        (work / "c").write_text("")
        return subprocess.CompletedProcess(cmd, 0, stdout=session_json(
            total_cost_usd=0.2, session_id="s2", subagent_stats={"by_type": {"v": 3}}), stderr="")

    def run_seq(self, launch=None, **kwargs):
        return runner.run_once(self.case, 0, "plain", "fable", "medium", None, ISOLATION,
                               launch=launch or self.launch, **kwargs)

    def test_steps_run_in_order_in_one_work_dir_with_overlays_and_step_checks(self):
        self.run_seq()
        self.assertEqual(self.seen, [
            ("step one", ["README.md"], []),
            ("step two", ["README.md", "a", "b", "notes.txt"], ["checked-1"]),
        ])

    def test_row_sums_steps_and_scores_new_failures(self):
        row = self.run_seq()
        self.assertFalse(row["passed"])
        self.assertAlmostEqual(row["cost_usd"], 0.3)
        self.assertEqual(row["subagents"], {"v": 4, "w": 2})
        self.assertEqual(row["session_id"], "s2")
        self.assertEqual(row["final_score"], 0.5)
        # Failing after step 2: a and d; only a was passing after step 1.
        self.assertEqual(row["score"], 0.75)
        self.assertIn("FAIL a", row["check_output"])
        self.assertEqual([s["failed"] for s in row["steps"]], [["c", "d"], ["a", "d"]])
        self.assertEqual([s["score"] for s in row["steps"]], [0.5, 0.5])
        self.assertEqual([s["session_id"] for s in row["steps"]], ["s1", "s2"])
        self.assertEqual([s["cost_usd"] for s in row["steps"]], [0.1, 0.2])
        self.assertEqual(set(row["steps"][0]),
                         {"passed", "score", "failed", "cost_usd", "duration_s", "subagents", "session_id", "error"})

    def test_error_in_a_step_is_recorded_and_later_steps_run(self):
        def launch(cmd, cwd, **kwargs):
            if cmd[2] == "step one":
                raise subprocess.TimeoutExpired(cmd, 1)
            return self.launch(cmd, cwd)

        row = self.run_seq(launch)
        self.assertEqual([s["error"] for s in row["steps"]], ["timeout", None])
        self.assertIn("timeout", row["error"])
        self.assertEqual(row["session_id"], "s2")
        self.assertAlmostEqual(row["cost_usd"], 0.2)

    def test_wipe_deletes_the_path_before_later_steps_only(self):
        def launch(cmd, cwd, **kwargs):
            checks = Path(cwd) / ".ratchet" / "checks"
            self.seen.append(checks.exists())
            checks.mkdir(parents=True, exist_ok=True)
            (checks / "c1.sh").write_text("")
            return subprocess.CompletedProcess(cmd, 0, stdout=session_json(), stderr="")

        self.run_seq(launch, wipe=".ratchet/checks")
        self.assertEqual(self.seen, [False, False])

    def test_wipe_does_not_follow_a_link_out_of_the_work_dir(self):
        outside = self.tmp / "outside"
        (outside / "checks").mkdir(parents=True)

        def launch(cmd, cwd, **kwargs):
            link = Path(cwd) / ".ratchet"
            if not link.is_symlink():
                link.symlink_to(outside)
            return subprocess.CompletedProcess(cmd, 0, stdout=session_json(), stderr="")

        self.run_seq(launch, wipe=".ratchet/checks")
        self.assertTrue((outside / "checks").is_dir())

    def test_kept_sequence_holds_each_steps_transcript_and_check_output(self):
        with mock.patch.object(runner, "PROJECTS", self.tmp / "projects"):
            def launch(cmd, cwd, **kwargs):
                proc = self.launch(cmd, cwd)
                sid = json.loads(proc.stdout)["session_id"]
                project = runner.PROJECTS / re.sub(r"[^A-Za-z0-9]", "-", str(Path(cwd).resolve()))
                project.mkdir(parents=True, exist_ok=True)
                (project / f"{sid}.jsonl").write_text(sid)
                return proc

            row = self.run_seq(launch, keep_dir=self.tmp / "artifacts")
        kept = Path(row["kept"])
        self.assertEqual((kept / "_transcript-1" / "s1.jsonl").read_text(), "s1")
        self.assertEqual((kept / "_transcript-2" / "s2.jsonl").read_text(), "s2")
        self.assertEqual(row["transcript"], str(kept / "_transcript-2"))
        self.assertIn("FAIL c", (kept / "_check_output-1.txt").read_text())
        self.assertIn("FAIL a", (kept / "_check_output-2.txt").read_text())

    def test_unknown_step_cost_is_charged_at_the_case_cap(self):
        row = {"cost_usd": 0.2, "steps": [{"cost_usd": None}, {"cost_usd": 0.2}]}
        self.assertAlmostEqual(runner.charge(row, self.case), 0.7)


class MainTest(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        self.root = tmp / "root"
        (self.root / "evals").mkdir(parents=True)
        (self.root / "evals" / "isolation.json").write_text(json.dumps(ISOLATION))
        self.cases = tmp / "cases"
        shutil.copytree(CANARY, self.cases / "canary")
        self.tmp = tmp
        patcher = mock.patch.object(runner, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.calls = []

    def launch(self, cmd, cwd, **kwargs):
        self.calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout=session_json(), stderr="")

    def run_main(self, *extra, launch=None):
        argv = ["--label", "t", "--cases-dir", str(self.cases), *extra]
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
            try:
                runner.main(argv, launch=launch or self.launch)
            except SystemExit as exc:
                return exc.code, err.getvalue()
        return 0, err.getvalue()

    def rows(self):
        out = self.root / "evals" / "results" / "t.jsonl"
        return [json.loads(line) for line in out.read_text().splitlines()]

    def test_total_cap_stops_before_a_run_that_could_exceed_it(self):
        def unknown_cost(cmd, cwd, **kwargs):
            self.calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, stdout="not json", stderr="")

        code, _ = self.run_main("--runs", "3", "--max-total-usd", "1.2", launch=unknown_cost)
        self.assertEqual(code, 2)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(len(self.rows()), 2)

    def test_arm_flag_names_the_arm(self):
        self.run_main("--runs", "1", "--arm", "selfcheck")
        self.assertEqual(self.rows()[0]["arm"], "selfcheck")

    def test_prompt_wrapper_replaces_the_task_token(self):
        (self.cases / "canary" / "prompt.md").write_text("Write {x} answer")
        wrapper = self.tmp / "wrapper.md"
        wrapper.write_text("/ratchet:run\n\n{task}\nEnd {y}.")
        self.run_main("--runs", "1", "--prompt-wrapper-file", str(wrapper))
        self.assertEqual(self.calls[0][2], "/ratchet:run\n\nWrite {x} answer\nEnd {y}.")

    def test_wrapper_without_task_token_exits_1_before_any_run(self):
        wrapper = self.tmp / "wrapper.md"
        wrapper.write_text("/ratchet:run\n\n{tsak}")
        code, err = self.run_main("--runs", "1", "--prompt-wrapper-file", str(wrapper))
        self.assertEqual(code, 1)
        self.assertIn("{task}", err)
        self.assertEqual(self.calls, [])
        self.assertFalse((self.root / "evals" / "results" / "t.jsonl").exists())

    def test_keep_all_keeps_a_passing_run(self):
        def passing(cmd, cwd, **kwargs):
            (Path(cwd) / "answer.txt").write_text("42\n")
            return subprocess.CompletedProcess(cmd, 0, stdout=session_json(), stderr="")

        self.run_main("--runs", "1", "--keep-all", launch=passing)
        dest = self.root / "evals" / "results" / "artifacts" / "t" / "canary-run0"
        row = self.rows()[0]
        self.assertTrue(row["passed"])
        self.assertEqual(row["kept"], str(dest))
        self.assertEqual((dest / "answer.txt").read_text(), "42\n")

    def test_plugin_dir_is_a_one_time_copy_of_plugin_parts(self):
        plugin = self.tmp / "repo"
        for rel in (".claude-plugin/plugin.json", "agents/verifier.md", "skills/run/SKILL.md",
                    "evals/cases/x/hidden/check.py", "README.md"):
            (plugin / rel).parent.mkdir(parents=True, exist_ok=True)
            (plugin / rel).write_text(rel)
        seen = []

        def launch(cmd, cwd, **kwargs):
            copy = Path(cmd[cmd.index("--plugin-dir") + 1])
            seen.append((copy, sorted(str(f.relative_to(copy)) for f in copy.rglob("*") if f.is_file())))
            return subprocess.CompletedProcess(cmd, 0, stdout=session_json(), stderr="")

        self.run_main("--runs", "2", "--plugin-dir", str(plugin), launch=launch)
        (copy, files), (copy2, _) = seen
        self.assertEqual(copy, copy2)
        self.assertNotEqual(copy.resolve(), plugin.resolve())
        self.assertEqual(files, [".claude-plugin/plugin.json", "agents/verifier.md", "skills/run/SKILL.md"])
        self.assertFalse(copy.exists())
        self.assertEqual(self.rows()[0]["arm"], "plugin")

    def test_wipe_path_outside_the_work_dir_exits_before_any_run(self):
        for path in ("/tmp/x", "../x", "a/../../x"):
            with self.subTest(path=path):
                code, err = self.run_main("--runs", "1", "--wipe-between-steps", path)
                self.assertEqual(code, 1)
                self.assertIn("inside the work directory", err)
                self.assertEqual(self.calls, [])

    def test_sequence_case_reaches_the_results_file(self):
        make_sequence_case(self.cases)
        self.run_main("--runs", "1", "--case", "seq", "--wipe-between-steps", ".ratchet/checks")
        row = self.rows()[0]
        self.assertEqual(len(row["steps"]), 2)
        self.assertEqual(len(self.calls), 2)

    def test_reused_label_exits_1_before_any_run(self):
        out = self.root / "evals" / "results" / "t.jsonl"
        out.parent.mkdir(parents=True)
        out.write_text("{}\n")
        code, err = self.run_main("--runs", "1")
        self.assertEqual(code, 1)
        self.assertIn("already exists", err)
        self.assertEqual(self.calls, [])
        self.assertEqual(out.read_text(), "{}\n")


if __name__ == "__main__":
    unittest.main()
