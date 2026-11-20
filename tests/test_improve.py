import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import improve

# The seconds tests hold whichever objective the rule file is set to.
RULE = {**json.loads((ROOT / "evals" / "improve" / "rule.json").read_text()), "objective": "seconds"}


def rows(case, arm, passes, fails, seconds=100.0):
    return [{"case": case, "arm": arm, "passed": i < passes, "duration_s": seconds, "run": i}
            for i in range(passes + fails)]


class PermutationTest(unittest.TestCase):
    def test_clearly_faster_b_has_a_small_p(self):
        p = improve.permutation_p([600 + i for i in range(10)], [400 + i for i in range(10)])
        self.assertLess(p, 0.01)

    def test_slower_or_equal_b_has_a_large_p(self):
        self.assertGreater(improve.permutation_p([400 + i for i in range(10)], [600 + i for i in range(10)]), 0.99)
        self.assertEqual(improve.permutation_p([5.0] * 6, [5.0] * 6), 1.0)

    def test_same_seed_gives_the_same_p(self):
        a, b = [3, 9, 4, 7, 6], [5, 2, 8, 1, 4]
        self.assertEqual(improve.permutation_p(a, b, seed=4), improve.permutation_p(a, b, seed=4))


class GuardTest(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        self.current, self.candidate = tmp / "current", tmp / "candidate"
        for part in (".claude-plugin", "agents", "skills"):
            shutil.copytree(ROOT / part, self.current / part)
            shutil.copytree(ROOT / part, self.candidate / part)
        self.skill = self.candidate / "skills" / "run" / "SKILL.md"

    def guard(self):
        return improve.guard(self.current, self.candidate, RULE)

    def test_small_edit_to_an_allowed_file_passes(self):
        self.skill.write_text(self.skill.read_text() + "\nKeep the verifier's input short.\n")
        self.assertEqual(self.guard(), [])

    def test_unchanged_candidate_is_rejected(self):
        self.assertEqual(len(self.guard()), 1)

    def test_change_to_another_file_is_rejected(self):
        self.skill.write_text(self.skill.read_text() + "\nx\n")
        (self.candidate / "skills" / "init" / "SKILL.md").write_text("changed")
        (self.candidate / "agents" / "extra.md").write_text("new")
        problems = self.guard()
        self.assertEqual(len(problems), 2)
        self.assertTrue(any("skills/init/SKILL.md" in p for p in problems))
        self.assertTrue(any("agents/extra.md" in p for p in problems))

    def test_changed_frontmatter_is_rejected(self):
        self.skill.write_text(self.skill.read_text().replace("Use only when", "Use when", 1))
        problems = self.guard()
        self.assertEqual(len(problems), 1)
        self.assertIn("frontmatter", problems[0])

    def test_removed_invariant_sentence_is_rejected(self):
        self.skill.write_text(self.skill.read_text().replace("Do not end your turn before the verifier has reported.", ""))
        problems = self.guard()
        self.assertEqual(len(problems), 1)
        self.assertIn("Do not end your turn before the verifier has reported", problems[0])

    def test_invariants_are_listed_in_the_proposer_request(self):
        request = (ROOT / "evals" / "improve" / "proposer.md").read_text()
        for sentence in (s for group in RULE["invariants"].values() for s in group):
            self.assertIn(sentence, request)


class DecideATest(unittest.TestCase):
    train = RULE["cases"]["train"]

    def decide(self, cand_passes, cand_seconds):
        cur = rows(self.train, "current", 29, 1, 600.0)
        for i, r in enumerate(cur):
            r["duration_s"] += i
        cand = rows(self.train, "candidate", cand_passes, 30 - cand_passes)
        for i, r in enumerate(cand):
            r["duration_s"] = cand_seconds + i
        return improve.decide_a(RULE, cur, cand)

    def test_faster_with_passes_within_one_passes(self):
        result = self.decide(28, 450.0)
        self.assertEqual(result["verdict"], "pass")
        self.assertEqual((result["current_passes"], result["candidate_passes"]), (29, 28))
        self.assertLess(result["p"], 0.05)

    def test_two_fewer_passes_is_rejected(self):
        result = self.decide(27, 450.0)
        self.assertEqual(result["verdict"], "reject")
        self.assertFalse(result["passes_ok"])
        self.assertTrue(result["faster"])

    def test_not_faster_is_rejected(self):
        result = self.decide(30, 600.0)
        self.assertEqual(result["verdict"], "reject")
        self.assertTrue(result["passes_ok"])
        self.assertFalse(result["faster"])


class DecideBTest(unittest.TestCase):
    cases = RULE["cases"]

    def arms(self, train=(57, 3), held=(29, 1), held_seconds=300.0, harm=10):
        cand = rows(self.cases["train"], "candidate", *train) + rows(self.cases["held_out"], "candidate", *held, held_seconds)
        for case in self.cases["harm_check"]:
            cand += rows(case, "candidate", harm, 10 - harm)
        cur = rows(self.cases["held_out"], "current", 29, 1, 300.0) + rows(self.cases["train"], "current", 0, 30)
        return {"current": cur, "candidate": cand}

    def test_all_checks_met_promotes(self):
        result = improve.decide_b(RULE, self.arms(held_seconds=314.0))
        self.assertEqual(result["verdict"], "promote")
        self.assertEqual((result["train_passes"], result["train_runs"]), (57, 60))

    def test_each_failed_check_rejects(self):
        for name, kwargs in (("train", {"train": (55, 5)}),
                             ("held_out", {"held": (27, 3)}),
                             ("harm_check", {"harm": 9}),
                             ("held_out_seconds", {"held_seconds": 316.0})):
            with self.subTest(name):
                result = improve.decide_b(RULE, self.arms(**kwargs))
                self.assertEqual(result["verdict"], "reject")
                self.assertEqual([k for k, ok in result["checks"].items() if not ok], [name])


def passes_rule():
    return improve.resolve({**RULE, "objective": "passes"})


def scored(case, arm, scores, seconds=100.0):
    return [{"case": case, "arm": arm, "passed": s == 1.0, "score": s, "duration_s": seconds, "run": i}
            for i, s in enumerate(scores)]


class DecideAPassesTest(unittest.TestCase):
    def decide(self, cand_scores, cand_seconds=110.0):
        cur = scored("t", "current", [1.0] * 10 + [0.7] * 30)
        return improve.decide_a(passes_rule(), cur, scored("t", "candidate", cand_scores, cand_seconds))

    def test_higher_score_within_margin_and_seconds_passes(self):
        result = self.decide([1.0] * 9 + [0.9] * 31)
        self.assertEqual(result["verdict"], "pass")
        self.assertLess(result["p"], 0.05)
        self.assertEqual((result["current_passes"], result["candidate_passes"]), (10, 9))

    def test_each_failed_condition_rejects(self):
        for name, scores, secs in (("higher", [1.0] * 10 + [0.7] * 30, 100.0),
                                   ("passes_ok", [1.0] * 8 + [0.9] * 32, 100.0),
                                   ("seconds_ok", [1.0] * 10 + [0.9] * 30, 111.0)):
            with self.subTest(name):
                result = self.decide(scores, secs)
                self.assertEqual(result["verdict"], "reject")
                self.assertEqual([k for k in ("higher", "passes_ok", "seconds_ok") if not result[k]], [name])


class DecideBPassesTest(unittest.TestCase):
    held, harm = ["h1", "h2"], ["x", "y", "z"]

    def arms(self, h2_passes=9, harm_fails=0):
        rule = passes_rule()
        rule["cases"] = {"train": "t", "held_out": self.held, "harm_check": self.harm}
        cur = rows("h1", "current", 9, 1) + rows("h2", "current", 9, 1)
        cand = rows("h1", "candidate", 9, 1, 500.0) + rows("h2", "candidate", h2_passes, 10 - h2_passes, 500.0)
        cand += rows("t", "candidate", 0, 40)
        for k, case in enumerate(self.harm):
            fails = harm_fails if k == 0 else 0
            cand += rows(case, "candidate", 10 - fails, fails)
        return improve.decide_b(rule, {"current": cur, "candidate": cand})

    def test_held_out_within_margin_and_clean_harm_check_promotes_without_train_or_seconds(self):
        result = self.arms(h2_passes=8)
        self.assertEqual(result["verdict"], "promote")
        self.assertEqual(set(result["checks"]), {"held_out h1", "held_out h2", "harm_check"})

    def test_each_failed_check_rejects(self):
        for name, kwargs in (("held_out h2", {"h2_passes": 7}), ("harm_check", {"harm_fails": 1})):
            with self.subTest(name):
                result = self.arms(**kwargs)
                self.assertEqual(result["verdict"], "reject")
                self.assertEqual([k for k, ok in result["checks"].items() if not ok], [name])


class StreamsTest(unittest.TestCase):
    def test_remainder_goes_to_the_last_stream_for_each_held_out_case(self):
        rule = {**RULE, "cases": {"train": "t", "held_out": ["h1", "h2"], "harm_check": ["x"]},
                "runs": {"b": {"current": {"held_out": 15}, "candidate": {"harm_check": 10}}}}
        found = improve.streams(rule, 3, "b")
        self.assertEqual([(label, runs) for label, _, _, runs in found],
                         [("imp3-b-current-h1-a", 10), ("imp3-b-current-h1-b", 5),
                          ("imp3-b-current-h2-a", 10), ("imp3-b-current-h2-b", 5),
                          ("imp3-b-candidate-x-a", 10)])

    def test_stage_a_starts_both_arms_together(self):
        rule = improve.resolve({**RULE, "objective": "passes"})
        lanes = improve.lanes(improve.streams(rule, 3, "a"))
        self.assertEqual(sorted(lane[0][1] for lane in lanes), ["candidate"] * 3 + ["current"] * 3)

    def test_stage_b_fits_six_lanes_with_both_held_out_arms_first(self):
        labels = [s[0] for s in improve.streams(RULE, 2, "b")]
        self.assertEqual(len(labels), 12)
        self.assertIn("imp2-b-current-code-long-bookings-a", labels)
        lanes = improve.lanes(improve.streams(RULE, 2, "b"))
        self.assertLessEqual(len(lanes), 6)
        self.assertEqual(sorted(lane[0][1] for lane in lanes), ["candidate"] * 3 + ["current"] * 3)
        self.assertTrue(all(lane[0][2] == RULE["cases"]["held_out"] for lane in lanes))


class ReportsTest(unittest.TestCase):
    def test_nothing_unmet_reads_the_opening_paragraph(self):
        quiet = ["I checked 71 requirements and found none that the code fails.",
                 "## Result: no unmet requirements found\n\nI checked 60 requirements.",
                 "**Result: all requirements I checked are met. No discrepancies found.**",
                 "Checked 58 requirements. I found no requirement that the code clearly fails. Two edge cases are open."]
        loud = ["I checked 80 requirements. Two are not met.",
                "Three requirements are not met, and I found no failures in the other behaviours.",
                "I checked 45 requirements and found one clear violation.",
                "Everything matched.\n\nI found no unmet requirement in the rest."]
        for text in quiet:
            self.assertTrue(improve.nothing_unmet(text), text)
        for text in loud:
            self.assertFalse(improve.nothing_unmet(text), text)

    def test_verifier_reports_come_from_subagent_files_in_order(self):
        def message(mid, *texts, kind="assistant"):
            return {"type": kind, "timestamp": "", "message": {"id": mid, "content": [{"type": "text", "text": t} for t in texts]}}

        with tempfile.TemporaryDirectory() as tmp:
            sub = Path(tmp) / "s1" / "subagents"
            sub.mkdir(parents=True)
            agents = {"agent-b": ("ratchet:verifier", "2026-01-01T00:00:02Z", ["Second report."]),
                      "agent-a": ("ratchet:verifier", "2026-01-01T00:00:01Z", ["First", "report."]),
                      "agent-c": ("Explore", "2026-01-01T00:00:00Z", ["Not a verifier."])}
            for name, (kind, stamp, texts) in agents.items():
                (sub / f"{name}.meta.json").write_text(json.dumps({"agentType": kind}))
                lines = [{"type": "user", "timestamp": stamp, "message": {"content": "go"}},
                         message("m1", "Working."), message("m2", texts[0]), *[message("m2", t) for t in texts[1:]]]
                (sub / f"{name}.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines))
            self.assertEqual(improve.verifier_reports(Path(tmp)), ["First\nreport.", "Second report."])


class SelectRunsTest(unittest.TestCase):
    def test_slowest_three_three_at_random_and_every_quiet_run(self):
        runs = [{"duration_s": float(i), "reports": ["Two are not met."]} for i in range(12)]
        runs[0]["reports"] = ["I found no unmet requirement.", "I found no unmet requirement."]
        runs[1]["reports"] = ["I found no unmet requirement.", "One is not met."]
        chosen = improve.select_runs(runs)
        seconds = [r["duration_s"] for r in chosen]
        self.assertEqual(seconds[:3], [11.0, 10.0, 9.0])
        self.assertEqual(len(set(seconds)), len(seconds))
        self.assertIn(0.0, seconds)
        self.assertEqual(chosen, improve.select_runs(runs))
        self.assertEqual(len(chosen), 7 if 0.0 not in seconds[3:6] else 6)


REPORT = """# Turn {n}

Stage A: {verdict}.

## Change

# Change

## Diff

Prose from CHANGE.md.

## Diff

```diff
+edit of turn {n}
```

## Runs

| arm | case | runs | passes |
|---|---|---|---|
| current | t | 40 | 3{n} |

## Stage A Decision

Decision of turn {n}.
"""


class HistoryTest(unittest.TestCase):
    def test_earlier_reports_give_diff_verdict_and_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for n, verdict in ((1, "reject"), (2, None), (4, "pass")):
                (base / f"turn-{n}").mkdir()
                if verdict:
                    (base / f"turn-{n}" / "report.md").write_text(REPORT.format(n=n, verdict=verdict))
            text = improve.history(3, base)
        for wanted in ("Turn 1", "Stage A: reject.", "+edit of turn 1", "| current | t | 40 | 31 |"):
            self.assertIn(wanted, text)
        for unwanted in ("Prose from CHANGE.md", "Decision of turn 1", "Turn 2", "Turn 4"):
            self.assertNotIn(unwanted, text)


class ApplyTest(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        self.root, self.turn = tmp / "root", tmp / "improve" / "turn-1"
        for base, text in ((self.root, "old\n"), (self.turn / "candidate", "new\n")):
            for path in improve.ALLOWED:
                (base / path).parent.mkdir(parents=True, exist_ok=True)
                (base / path).write_text(text)
        for name, value in (("ROOT", self.root), ("IMPROVE", tmp / "improve")):
            patcher = mock.patch.object(improve, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def contents(self):
        return [(self.root / path).read_text() for path in improve.ALLOWED]

    def test_refuses_unless_the_last_verdict_is_promote(self):
        for report in (None, "# Turn 1\n\nStage A: pass.\n", "# Turn 1\n\nStage A: pass. Stage B: reject.\n"):
            with self.subTest(report):
                if report:
                    (self.turn / "report.md").write_text(report)
                with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                    improve.apply(1)
                self.assertEqual(self.contents(), ["old\n", "old\n"])

    def test_promote_copies_the_two_files(self):
        (self.turn / "report.md").write_text("# Turn 1\n\nStage A: pass. Stage B: promote.\n")
        with redirect_stdout(io.StringIO()) as out:
            improve.apply(1)
        self.assertEqual(self.contents(), ["new\n", "new\n"])
        for path in improve.ALLOWED:
            self.assertIn(path, out.getvalue())


if __name__ == "__main__":
    unittest.main()
