import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import summarize


def row(shape, passed, cost, duration=10.0):
    return {"case": "c", "shape": shape, "passed": passed, "cost_usd": cost, "duration_s": duration}


class ByShapeTest(unittest.TestCase):
    def test_score_is_pass_rate_and_cost_is_mean(self):
        rows = [row("code", True, 1.0), row("code", False, 3.0), row("data", True, 0.5)]
        result = summarize.by_shape(rows)
        self.assertEqual(result["code"], {"runs": 2, "costed": 2, "score": 0.5, "partial": 0.5, "cost_usd": 2.0, "duration_s": 10.0, "broken": 0})
        self.assertEqual(result["data"]["score"], 1.0)

    def test_partial_is_mean_score_with_fallback_for_old_rows(self):
        rows = [{**row("code", False, 1.0), "score": 0.5}, row("code", True, 1.0), row("code", False, 1.0)]
        self.assertEqual(summarize.by_shape(rows)["code"]["partial"], 0.5)

    def test_unknown_cost_is_left_out_of_the_cost_mean(self):
        rows = [row("code", True, 1.0), row("code", False, None)]
        self.assertEqual(summarize.by_shape(rows)["code"]["cost_usd"], 1.0)

    def test_shape_with_no_known_cost_reports_none(self):
        self.assertIsNone(summarize.by_shape([row("code", False, None)])["code"]["cost_usd"])

    def test_costed_counts_runs_with_known_cost(self):
        rows = [row("code", True, 1.0), row("code", False, None), row("code", True, 0.0)]
        self.assertEqual(summarize.by_shape(rows)["code"]["costed"], 2)

    def test_broken_counts_check_errors_and_timeouts(self):
        rows = [{**row("code", False, 1.0), "check_output": "check_error: boom"},
                {**row("code", False, 1.0), "check_output": "check_timeout"}, row("code", False, 1.0)]
        self.assertEqual(summarize.by_shape(rows)["code"]["broken"], 2)


class NoiseFloorTest(unittest.TestCase):
    def test_floor_is_gap_between_two_batches(self):
        a = [row("code", True, 1.0), row("code", True, 1.0)]
        b = [row("code", True, 2.0), row("code", False, 2.0)]
        floor = summarize.noise_floor(a, b)
        self.assertEqual(floor["code"]["score"], 0.5)
        self.assertEqual(floor["code"]["cost_rel"], 0.5)

    def test_floor_reports_partial_gap(self):
        a = [{**row("code", False, 1.0), "score": 0.5}]
        b = [{**row("code", False, 1.0), "score": 0.9}]
        self.assertAlmostEqual(summarize.noise_floor(a, b)["code"]["partial"], 0.4)

    def test_mismatched_shapes_raise_naming_them(self):
        a = [row("code", True, 1.0), row("data", True, 1.0)]
        b = [row("code", True, 1.0), row("docs", True, 1.0)]
        with self.assertRaises(ValueError) as ctx:
            summarize.noise_floor(a, b)
        self.assertIn("data", str(ctx.exception))
        self.assertIn("docs", str(ctx.exception))

    def test_mismatched_cases_raise_naming_them(self):
        a = [case_row("x", True), case_row("stopped-early", True)]
        b = [case_row("x", True), case_row("only-b", True)]
        with self.assertRaises(ValueError) as ctx:
            summarize.noise_floor(a, b)
        self.assertIn("stopped-early", str(ctx.exception))
        self.assertIn("only-b", str(ctx.exception))

    def test_floor_reports_run_and_costed_counts_per_batch(self):
        a = [row("code", True, 1.0), row("code", True, None)]
        b = [row("code", True, 2.0)]
        floor = summarize.noise_floor(a, b)["code"]
        self.assertEqual((floor["runs_a"], floor["runs_b"], floor["costed_a"], floor["costed_b"]), (2, 1, 1, 1))


class FisherTest(unittest.TestCase):
    def test_equal_arms_give_no_evidence(self):
        self.assertGreater(summarize.fisher_one_sided(20, 30, 20, 30), 0.5)

    def test_large_gap_gives_small_value(self):
        self.assertLess(summarize.fisher_one_sided(40, 60, 55, 60), 0.001)

    def test_small_table_matches_hand_value(self):
        # A 1/4, B 3/4: 4 passes in 8 runs, C(8,4) = 70 equally likely splits.
        # B gets 3 passes in C(4,3)*C(4,1) = 16 of them, 4 passes in C(4,4)*C(4,0) = 1.
        # P(B >= 3) = 17/70 = 0.242857
        self.assertAlmostEqual(summarize.fisher_one_sided(1, 4, 3, 4), 17 / 70, places=6)
        self.assertAlmostEqual(summarize.fisher_one_sided(1, 4, 3, 4), 0.242857, places=6)

    def test_no_passes_or_all_passes_give_one(self):
        self.assertEqual(summarize.fisher_one_sided(0, 10, 0, 10), 1.0)
        self.assertEqual(summarize.fisher_one_sided(10, 10, 10, 10), 1.0)


def case_row(case, passed, cost=1.0, duration=10.0, **extra):
    return {"case": case, "shape": "code", "passed": passed, "cost_usd": cost, "duration_s": duration, **extra}


class CompareTest(unittest.TestCase):
    def test_reports_each_arm_per_case_and_pooled(self):
        a = [case_row("x", True, 1.0, 10.0), case_row("x", False, None, 20.0, score=0.5), case_row("y", False, 3.0)]
        b = [case_row("x", True, 2.0), case_row("y", True, 2.0), case_row("y", True, 4.0, 30.0)]
        result = summarize.compare(a, b)
        self.assertEqual(result["cases"]["x"]["a"],
                         {"runs": 2, "passes": 1, "partial": 0.75, "cost_usd": 1.0, "duration_s": 15.0, "broken": 0})
        self.assertEqual(result["cases"]["y"]["b"]["passes"], 2)
        self.assertEqual(result["pooled"]["a"]["runs"], 3)
        self.assertEqual(result["pooled"]["b"]["passes"], 3)
        self.assertEqual(result["pooled"]["fisher_p"], summarize.fisher_one_sided(1, 3, 3, 3))

    def test_cost_is_none_when_no_cost_is_known(self):
        result = summarize.compare([case_row("x", True, None)], [case_row("x", True, 1.0)])
        self.assertIsNone(result["pooled"]["a"]["cost_usd"])

    def test_broken_counts_check_errors_and_timeouts(self):
        b = [case_row("x", False, check_output="check_error: boom"), case_row("x", False, check_output="check_timeout"),
             case_row("x", False, check_output="FAIL check_timeout"), case_row("x", False)]
        self.assertEqual(summarize.compare([case_row("x", True)], b)["pooled"]["b"]["broken"], 2)

    def test_glob_ignores_other_cases(self):
        a = [case_row("long-1", True), case_row("short-1", True)]
        b = [case_row("long-1", False)]
        result = summarize.compare(a, b, cases="long-*")
        self.assertEqual(list(result["cases"]), ["long-1"])
        self.assertEqual(result["pooled"]["a"]["runs"], 1)

    def test_cases_in_one_arm_only_raise_naming_them(self):
        a = [case_row("x", True), case_row("only-a", True)]
        b = [case_row("x", True), case_row("only-b", True)]
        with self.assertRaises(ValueError) as ctx:
            summarize.compare(a, b)
        self.assertIn("only-a", str(ctx.exception))
        self.assertIn("only-b", str(ctx.exception))


def run_main(*args):
    """Run main with the given argv; return (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    code = None
    with mock.patch.object(sys, "argv", ["summarize.py", *args]), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            summarize.main()
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class MainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, name, rows):
        path = Path(self.tmp.name) / name
        path.write_text("\n".join(json.dumps(r) for r in rows))
        return str(path)

    def test_wrong_argument_count_prints_usage_and_exits_1(self):
        for args in [(), ("report",), ("report", "a", "b"), ("floor", "a"), ("floor", "a", "b", "c")]:
            with self.subTest(args=args):
                code, _, err = run_main(*args)
                self.assertEqual(code, 1)
                self.assertIn("usage:", err)

    def test_floor_with_mismatched_shapes_exits_1_naming_them(self):
        a = self.write("a.jsonl", [row("code", True, 1.0)])
        b = self.write("b.jsonl", [row("data", True, 1.0)])
        code, _, err = run_main("floor", a, b)
        self.assertEqual(code, 1)
        self.assertIn("code", err)
        self.assertIn("data", err)

    def test_report_has_costed_runs_column_after_runs(self):
        a = self.write("a.jsonl", [row("code", True, 1.0), row("code", True, None)])
        _, out, _ = run_main("report", a)
        self.assertTrue(out.startswith("| shape | runs | costed runs | score | partial |"))

    def test_report_prints_per_case_table_sorted_by_name(self):
        rows = [{**row("code", True, 1.0), "case": "b"}, {**row("code", False, 3.0), "case": "a", "score": 0.5},
                {**row("code", True, 1.0), "case": "a"}]
        _, out, _ = run_main("report", self.write("a.jsonl", rows))
        self.assertIn("| case | runs | passes | partial | cost per run |", out)
        self.assertLess(out.index("| a | 2 | 1 | 0.75 | 2.00 |"), out.index("| b | 1 | 1 | 1.00 | 1.00 |"))

    def test_report_shows_broken_checks_per_shape_and_per_case(self):
        rows = [{**row("code", False, 1.0), "check_output": "check_timeout"}, row("code", True, 1.0)]
        _, out, _ = run_main("report", self.write("a.jsonl", rows))
        self.assertIn("| shape | runs | costed runs | score | partial | cost per run | seconds per run | broken |", out)
        self.assertIn("| code | 2 | 2 | 0.50 | 0.50 | 1.00 | 10 | 1 |", out)
        self.assertIn("| case | runs | passes | partial | cost per run | broken |", out)
        self.assertIn("| c | 2 | 1 | 0.50 | 1.00 | 1 |", out)

    def test_report_total_cost_is_unknown_when_no_cost_is_known(self):
        _, out, _ = run_main("report", self.write("a.jsonl", [row("code", True, None)]))
        self.assertIn("total cost: unknown,", out)

    def test_compare_prints_case_and_pooled_rows_fisher_and_broken(self):
        a1 = self.write("a1.jsonl", [case_row("x", False, 1.0), case_row("y", True, 1.0)])
        a2 = self.write("a2.jsonl", [case_row("x", False, 3.0, check_output="check_timeout")])
        b = self.write("b.jsonl", [case_row("x", True, 2.0), case_row("x", True, 2.0), case_row("y", True, 2.0),
                                   case_row("z", True, 2.0)])
        code, out, _ = run_main("compare", f"{a1},{a2}", b, "--cases", "[xy]")
        self.assertIsNone(code)
        self.assertIn("| case | runs A | passes A | partial A | cost per run A | runs B | passes B | partial B | cost per run B |", out)
        self.assertIn("| x | 2 | 0 | 0.00 | 2.00 | 2 | 2 | 1.00 | 2.00 |", out)
        self.assertIn("| pooled | 3 | 1 | 0.33 | 1.67 | 3 | 3 | 1.00 | 2.00 |", out)
        self.assertIn(f"fisher p: {summarize.fisher_one_sided(1, 3, 3, 3):.4f}", out)
        self.assertIn("broken checks: A 1, B 0", out)
        self.assertNotIn("| z |", out)

    def test_compare_with_mismatched_cases_exits_1_naming_them(self):
        a = self.write("a.jsonl", [case_row("alpha", True)])
        b = self.write("b.jsonl", [case_row("beta", True)])
        code, _, err = run_main("compare", a, b)
        self.assertEqual(code, 1)
        self.assertIn("alpha", err)
        self.assertIn("beta", err)

    def test_floor_table_shows_counts_before_floor_columns(self):
        a = self.write("a.jsonl", [row("code", True, 1.0)])
        _, out, _ = run_main("floor", a, a)
        self.assertTrue(out.startswith("| shape | runs A | runs B | costed A | costed B | score floor | partial floor |"))


if __name__ == "__main__":
    unittest.main()
