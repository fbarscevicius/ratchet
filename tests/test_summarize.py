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
        self.assertEqual(result["code"], {"runs": 2, "costed": 2, "score": 0.5, "partial": 0.5, "cost_usd": 2.0, "duration_s": 10.0})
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

    def test_floor_reports_run_and_costed_counts_per_batch(self):
        a = [row("code", True, 1.0), row("code", True, None)]
        b = [row("code", True, 2.0)]
        floor = summarize.noise_floor(a, b)["code"]
        self.assertEqual((floor["runs_a"], floor["runs_b"], floor["costed_a"], floor["costed_b"]), (2, 1, 1, 1))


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

    def test_floor_table_shows_counts_before_floor_columns(self):
        a = self.write("a.jsonl", [row("code", True, 1.0)])
        _, out, _ = run_main("floor", a, a)
        self.assertTrue(out.startswith("| shape | runs A | runs B | costed A | costed B | score floor | partial floor |"))


if __name__ == "__main__":
    unittest.main()
