import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fork_run
import runner
from test_runner import ISOLATION, make_sequence_case, session_json


def variant(plugin, parent=None, delete=()):
    return {"plugin": plugin, "parent": parent, "delete": list(delete)}


class ForkTest(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        self.tmp = tmp
        self.case = runner.load_case(make_sequence_case(tmp))
        self.seen = []

    def launch(self, cmd, cwd, **kwargs):
        """Step one writes a, b, .ratchet/checks and `from` naming its plugin; step two writes c."""
        work = Path(cwd)
        plugin = Path(cmd[cmd.index("--plugin-dir") + 1]).name
        origin = (work / "from").read_text() if (work / "from").exists() else None
        self.seen.append((cmd[2], plugin, origin, str(work), sorted(p.name for p in work.iterdir())))
        if cmd[2] == "step one":
            for n in "ab":
                (work / n).write_text("")
            (work / ".ratchet" / "checks").mkdir(parents=True)
            (work / "from").write_text(plugin)
            return subprocess.CompletedProcess(cmd, 0, stdout=session_json(session_id=f"s1-{plugin}"), stderr="")
        (work / "c").write_text("")
        return subprocess.CompletedProcess(cmd, 0, stdout=session_json(
            session_id=f"s2-{plugin}", total_cost_usd=0.2, subagent_stats={"by_type": {"v": 2}}), stderr="")

    def run_tree(self, tree, launch=None):
        plugins = {name: self.tmp / name for name in ("px", "py", "pz")}
        return list(fork_run.run_unit(self.case, tree, 4, plugins, self.tmp / "kept", "lab", "haiku", "medium",
                                      ISOLATION, "{task}", launch or self.launch))

    def test_steps_run_in_order_and_a_child_starts_from_its_parents_files(self):
        tree = [{"x": variant("px"), "y": variant("py")},
                {"x2": variant("pz", "x"), "y2": variant("pz", "y")}]
        self.run_tree(tree)
        self.assertEqual([s[0] for s in self.seen], ["step one"] * 2 + ["step two"] * 2)
        children = sorted((s[2], s[4]) for s in self.seen[2:])
        files = [".ratchet", "README.md", "a", "b", "from", "notes.txt"]
        self.assertEqual(children, [("px", files), ("py", files)])
        self.assertEqual(len({s[3] for s in self.seen}), 4)

    def test_delete_removes_the_path_before_the_child_session(self):
        tree = [{"x": variant("px")},
                {"kept": variant("pz", "x"), "wiped": variant("py", "x", [".ratchet"])}]
        self.run_tree(tree)
        seen = {s[1]: s[4] for s in self.seen[1:]}
        self.assertIn(".ratchet", seen["pz"])
        self.assertNotIn(".ratchet", seen["py"])

    def test_parent_outputs_are_kept_but_not_visible_to_the_child(self):
        tree = [{"x": variant("px")}, {"x": variant("px", "x")}]
        rows = self.run_tree(tree)
        parent = Path(rows[0]["kept"])
        self.assertEqual(parent, self.tmp / "kept" / "unit4" / "step1-x")
        self.assertIn("FAIL c", (parent / "_check_output.txt").read_text())
        self.assertFalse(any(name.startswith("_") for name in self.seen[1][4]))

    def test_rows_carry_step_fields_and_failed_names(self):
        tree = [{"x": variant("px")}, {"x": variant("px", "x"), "y": variant("pz", "x")}]
        rows = self.run_tree(tree)
        self.assertEqual([(r["step"], r["variant"], r["parent"]) for r in rows],
                         [(1, "x", None), (2, "x", "x"), (2, "y", "x")])
        row = rows[1]
        self.assertEqual(set(row), {"label", "case", "unit", "step", "variant", "parent", "plugin", "model", "effort",
                                    "passed", "score", "failed", "checks_total", "checks_passed", "cost_usd",
                                    "duration_s", "num_turns", "subagents", "session_id", "error", "kept",
                                    "check_output"})
        self.assertEqual((row["label"], row["case"], row["unit"], row["plugin"], row["model"]),
                         ("lab", "seq", 4, "px", "haiku"))
        self.assertEqual((row["passed"], row["score"], row["failed"]), (False, 0.75, ["d"]))
        self.assertEqual((row["checks_passed"], row["checks_total"]), (3, 4))
        self.assertEqual((row["cost_usd"], row["subagents"], row["session_id"]), (0.2, {"v": 2}, "s2-px"))
        self.assertEqual(rows[0]["failed"], ["c", "d"])
        self.assertEqual(row["kept"], str(self.tmp / "kept" / "unit4" / "step2-x"))

    def test_an_error_is_recorded_and_the_child_still_runs(self):
        def launch(cmd, cwd, **kwargs):
            if cmd[2] == "step one" and "px" in cmd[cmd.index("--plugin-dir") + 1]:
                self.launch(cmd, cwd)
                raise subprocess.TimeoutExpired(cmd, 1)
            return self.launch(cmd, cwd)

        tree = [{"x": variant("px"), "y": variant("py")}, {"x": variant("pz", "x")}]
        rows = self.run_tree(tree, launch)
        self.assertEqual([r["error"] for r in rows], ["timeout", None, None])
        self.assertIn("a", self.seen[-1][4])


class PluginTest(unittest.TestCase):
    def test_replacement_files_are_laid_over_a_clean_plugin_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            for rel in (".claude-plugin/plugin.json", "agents/verifier.md", "agents/maker.md",
                        "skills/run/SKILL.md", "skills/init/SKILL.md", "roles/editor.md", "evals/x/check.py"):
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                (repo / rel).write_text(rel)
            for rel in ("skills/run/SKILL.md", "agents/verifier.md", "CHANGE.md"):
                (repo / "cand" / rel).parent.mkdir(parents=True, exist_ok=True)
                (repo / "cand" / rel).write_text("new")
            tree = [{"a": variant(".")}, {"a": variant(".", "a"), "b": variant("cand", "a")}]
            plugins = fork_run.build_plugins(tree, repo, Path(tmp) / "plugins")
            self.assertEqual(set(plugins), {".", "cand"})
            files = {p: {str(f.relative_to(d)): f.read_text() for f in d.rglob("*") if f.is_file()}
                     for p, d in plugins.items()}
        self.assertEqual(files["."]["skills/run/SKILL.md"], "skills/run/SKILL.md")
        self.assertEqual(sorted(files["."]), sorted(files["cand"]))
        self.assertNotIn("evals/x/check.py", files["."])
        self.assertEqual((files["cand"]["skills/run/SKILL.md"], files["cand"]["agents/verifier.md"]), ("new", "new"))
        self.assertEqual(files["cand"]["agents/maker.md"], "agents/maker.md")


class TreeTest(unittest.TestCase):
    def test_delete_path_outside_the_work_dir_is_rejected(self):
        for path in ("/tmp/x", "../x", "a/../../x"):
            with self.subTest(path=path):
                tree = [{"a": variant(".")}, {"a": variant(".", "a", [path])}]
                with self.assertRaisesRegex(ValueError, "inside the work directory"):
                    fork_run.validate_tree(tree)

    def test_parent_must_be_a_variant_of_the_previous_step(self):
        for tree in ([{"a": variant(".", "a")}], [{"a": variant(".")}, {"b": variant(".", "z")}]):
            with self.subTest(tree=tree), self.assertRaisesRegex(ValueError, "parent"):
                fork_run.validate_tree(tree)

    def test_stage_trees_validate(self):
        for name in ("tree-a.json", "tree-current.json"):
            with self.subTest(name=name):
                fork_run.validate_tree(json.loads((fork_run.ROOT / "evals" / "improve" / "turn-6" / name).read_text()))


if __name__ == "__main__":
    unittest.main()
