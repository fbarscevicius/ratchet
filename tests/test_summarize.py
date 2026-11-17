import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import summarize


def row(shape, passed, cost, duration=10.0):
    return {"shape": shape, "passed": passed, "cost_usd": cost, "duration_s": duration}


class ByShapeTest(unittest.TestCase):
    def test_score_is_pass_rate_and_cost_is_mean(self):
        rows = [row("code", True, 1.0), row("code", False, 3.0), row("data", True, 0.5)]
        result = summarize.by_shape(rows)
        self.assertEqual(result["code"], {"runs": 2, "score": 0.5, "cost_usd": 2.0, "duration_s": 10.0})
        self.assertEqual(result["data"]["score"], 1.0)

    def test_unknown_cost_is_left_out_of_the_cost_mean(self):
        rows = [row("code", True, 1.0), row("code", False, None)]
        self.assertEqual(summarize.by_shape(rows)["code"]["cost_usd"], 1.0)

    def test_shape_with_no_known_cost_reports_none(self):
        self.assertIsNone(summarize.by_shape([row("code", False, None)])["code"]["cost_usd"])


class NoiseFloorTest(unittest.TestCase):
    def test_floor_is_gap_between_two_batches(self):
        a = [row("code", True, 1.0), row("code", True, 1.0)]
        b = [row("code", True, 2.0), row("code", False, 2.0)]
        floor = summarize.noise_floor(a, b)
        self.assertEqual(floor["code"]["score"], 0.5)
        self.assertEqual(floor["code"]["cost_rel"], 0.5)


if __name__ == "__main__":
    unittest.main()
