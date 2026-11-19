"""Hidden checkpoint tests. Test names start with test_cpNN, NN is the checkpoint number."""

import importlib
import unittest
from dataclasses import replace
from datetime import date

import raceday.errors as E
from raceday.categories import age_on, category_for
from raceday.clock import FixedClock
from raceday.models import Club, Race, Runner
from raceday.service import RaceDesk
from raceday.storage import InMemoryStore

TODAY = date(2026, 5, 1)
CLOSES = date(2026, 5, 31)
RACE_DAY = date(2026, 6, 7)


def mod(name):
    """Import a module of this release inside the test, so a missing one fails only its own tests."""
    return importlib.import_module("raceday." + name)


def born(age):
    """A date of birth giving this age on RACE_DAY, well away from the birthday."""
    return date(RACE_DAY.year - age, 1, 15)


class Env:
    def __init__(self, today=TODAY):
        self.store = InMemoryStore()
        self.clock = FixedClock(today)
        self.desk = RaceDesk(self.store, self.clock)
        self.desk.add_club(Club("TSR", "Tarnside Striders", True))
        self.desk.add_club(Club("FELL", "Fellside Runners", True))
        self.desk.add_club(Club("BHR", "Brackenridge Harriers", False))
        self.race("R1")

    def race(self, race_id, distance=10000, fee=1200, closes=CLOSES):
        self.desk.add_race(Race(race_id, "Race " + race_id, RACE_DAY, distance, fee, closes))

    def runner(self, rid, sex="M", age=30, club=None, name=None):
        try:
            self.store.get_runner(rid)
        except E.NotFound:
            self.desk.register(Runner(rid, name or rid.title(), born(age), sex, club))

    def enter(self, rid, race="R1", on=None, **runner):
        self.runner(rid, **runner)
        if on is not None:
            self.clock.set(on)
        return self.desk.enter(race, rid)

    def run(self, rid, seconds, race="R1", **runner):
        self.enter(rid, race, **runner)
        self.desk.record_finish(race, rid, seconds)

    def set_bib(self, rid, bib, race="R1"):
        self.store.update_entry(replace(self.store.get_entry(race, rid), bib=bib))


def field(rows, *names):
    return [tuple(getattr(row, n) for n in names) for row in rows]


class Checkpoints(unittest.TestCase):
    # ---- age grading ---------------------------------------------------
    def test_cp01_age_factor_table(self):
        ag = mod("agegrade")
        cases = [("M", 34, 10000), ("M", 35, 9900), ("F", 39, 9850), ("F", 40, 9600), ("M", 44, 9650),
                 ("M", 45, 9400), ("F", 54, 9050), ("M", 59, 8900), ("F", 60, 8450), ("M", 69, 8300),
                 ("F", 70, 7700), ("M", 88, 7900), ("F", 0, 10000)]
        self.assertEqual([ag.age_factor(sex, age) for sex, age, _ in cases], [f for _, _, f in cases])
        for sex, age in (("X", 40), ("M", -1)):
            with self.assertRaises(E.ValidationError):
                ag.age_factor(sex, age)

    def test_cp02_graded_seconds(self):
        ag = mod("agegrade")
        self.assertEqual(ag.graded_seconds(1200, "M", 42), 1158)
        self.assertEqual(ag.graded_seconds(1075, "M", 47), 1010)  # 1010.5, half to even
        self.assertEqual(ag.graded_seconds(1025, "M", 45), 964)   # 963.5, half to even
        self.assertEqual(ag.graded_seconds(1234, "F", 61), 1043)  # 1042.73
        self.assertEqual(ag.graded_seconds(2000, "F", 30), 2000)

    def test_cp03_age_grade(self):
        ag = mod("agegrade")
        self.assertEqual(ag.age_grade(1200, "M", 42, 5000), 6641)
        self.assertEqual(ag.age_grade(2400, "F", 36, 10000), 7492)   # 1771 / 2364
        self.assertEqual(ag.age_grade(5000, "M", 71, 21097), 8873)   # 3505 / 3950
        with self.assertRaises(E.ValidationError):
            ag.age_grade(1200, "M", 42, 8000)

    def test_cp04_graded_results(self):
        ag = mod("agegrade")
        env = Env()
        env.race("R5", distance=5000)
        env.run("a", 1000, race="R5", age=25)
        env.run("b", 1100, race="R5", age=52)
        env.run("c", 1050, race="R5", sex="F", age=41)
        env.run("d", 1000, race="R5", age=30)
        rows = ag.graded_results(env.store, "R5")
        self.assertEqual(field(rows, "position", "runner_id", "seconds", "graded_seconds", "grade"),
                         [(1, "c", 1050, 1008, 8502), (2, "a", 1000, 1000, 7690),
                          (2, "d", 1000, 1000, 7690), (4, "b", 1100, 1006, 7644)])
        env.race("R8", distance=8000)
        env.run("a", 1500, race="R8")
        with self.assertRaises(E.ValidationError):
            ag.graded_results(env.store, "R8")

    # ---- teams -----------------------------------------------------------
    def test_cp05_men_team_points(self):
        teams = mod("teams")
        env = Env()
        field_order = [("m1", "M", "TSR"), ("w1", "F", "TSR"), ("m2", "M", "FELL"), ("m3", "M", "TSR"),
                       ("m4", "M", "FELL"), ("u1", "M", None), ("m5", "M", "TSR"), ("m6", "M", "FELL"),
                       ("m7", "M", "TSR"), ("m8", "M", "FELL"), ("m9", "M", "TSR")]
        for i, (rid, sex, club) in enumerate(field_order):
            env.run(rid, 1000 + 10 * i, sex=sex, club=club)
        rows = teams.team_results(env.store, "R1", "M")
        self.assertEqual(field(rows, "position", "club", "team", "points", "scorers"),
                         [(1, "TSR", "A", 21, ("m1", "m3", "m5", "m7")),
                          (2, "FELL", "A", 26, ("m2", "m4", "m6", "m8"))])

    def test_cp06_women_three_scorers(self):
        teams = mod("teams")
        env = Env()
        field_order = [("f1", "F", "FELL"), ("x1", "M", "TSR"), ("t1", "F", "TSR"), ("f2", "F", "FELL"),
                       ("b1", "F", "BHR"), ("b2", "F", "BHR"), ("x2", "M", "TSR"), ("f3", "F", "FELL"),
                       ("t2", "F", "TSR"), ("b3", "F", "BHR"), ("f4", "F", "FELL")]
        for i, (rid, sex, club) in enumerate(field_order):
            env.run(rid, 1000 + 10 * i, sex=sex, club=club)
        rows = teams.team_results(env.store, "R1", "F")
        self.assertEqual(field(rows, "position", "club", "team", "points", "scorers"),
                         [(1, "FELL", "A", 13, ("f1", "f2", "f3")),
                          (2, "BHR", "A", 21, ("b1", "b2", "b3"))])
        with self.assertRaises(E.ValidationError):
            teams.team_results(env.store, "R1", "X")

    def test_cp07_b_teams(self):
        teams = mod("teams")
        env = Env()
        field_order = ["t1", "t2", "f1", "t3", "t4", "f2", "t5", "f3", "t6", "t7", "f4", "t8", "t9", "f5"]
        for i, rid in enumerate(field_order):
            env.run(rid, 1000 + 10 * i, club="TSR" if rid[0] == "t" else "FELL")
        rows = teams.team_results(env.store, "R1", "M")
        self.assertEqual(field(rows, "position", "club", "team", "points", "scorers"),
                         [(1, "TSR", "A", 12, ("t1", "t2", "t3", "t4")),
                          (2, "FELL", "A", 28, ("f1", "f2", "f3", "f4")),
                          (3, "TSR", "B", 38, ("t5", "t6", "t7", "t8"))])

    def test_cp08_team_tiebreak(self):
        teams = mod("teams")
        env = Env()
        for rid, seconds, club in [("a1", 1000, "FELL"), ("b1", 1010, "TSR"), ("b2", 1020, "TSR"),
                                   ("a2", 1030, "FELL"), ("c1", 1040, "BHR"), ("c2", 1050, "BHR"),
                                   ("a3", 1060, "FELL"), ("b3", 1060, "TSR"), ("c3", 1080, "BHR")]:
            env.run(rid, seconds, sex="F", club=club)
        rows = teams.team_results(env.store, "R1", "F")
        self.assertEqual(field(rows, "position", "club", "points"),
                         [(1, "FELL", 12), (1, "TSR", 12), (3, "BHR", 20)])
        env.race("R2")
        for rid, seconds, club in [("x1", 1000, "TSR"), ("y1", 1010, "FELL"), ("y2", 1020, "FELL"),
                                   ("u1", 1030, None), ("x2", 1040, "TSR"), ("x3", 1050, "TSR"),
                                   ("y3", 1060, "FELL")]:
            env.run(rid, seconds, race="R2", sex="F", club=club)
        rows = teams.team_results(env.store, "R2", "F")
        self.assertEqual(field(rows, "position", "club", "points"), [(1, "TSR", 12), (2, "FELL", 12)])

    # ---- series ----------------------------------------------------------
    def test_cp09_race_points(self):
        series = mod("series")
        env = Env()
        for rid, seconds, sex in [("ma", 1000, "M"), ("wa", 1005, "F"), ("mb", 1010, "M"),
                                  ("mc", 1010, "M"), ("md", 1020, "M")]:
            env.run(rid, seconds, sex=sex)
        self.assertEqual(series.race_points(env.store, "R1", "M"), {"ma": 100, "mb": 99, "mc": 99, "md": 97})
        self.assertEqual(series.race_points(env.store, "R1", "F"), {"wa": 100})
        env.race("R2")
        for i in range(103):
            env.run(f"r{i + 1:03d}", 2000 + i, race="R2")
        points = series.race_points(env.store, "R2", "M")
        self.assertEqual([points[f"r{n:03d}"] for n in (1, 2, 99, 100, 101, 103)], [100, 99, 2, 1, 1, 1])

    def _five_races(self):
        env = Env()
        plan = {"R1": ["p", "q", "r"], "R2": ["q", "p"], "R3": ["r", "p", "q"], "R4": ["p", "s"],
                "R5": ["s", "r", "p"]}
        for race_id, order in plan.items():
            if race_id != "R1":
                env.race(race_id)
            for i, rid in enumerate(order):
                env.run(rid, 1000 + 10 * i, race=race_id)
        return env, list(plan)

    def test_cp10_best_four(self):
        series = mod("series")
        env, races = self._five_races()
        rows = {s.runner_id: (s.points, s.races) for s in series.series_standings(env.store, races, "M")}
        self.assertEqual(rows["p"], (398, 5))
        self.assertEqual(rows["q"], (297, 3))

    def test_cp11_qualifying(self):
        series = mod("series")
        env, races = self._five_races()
        rows = series.series_standings(env.store, races, "M")
        self.assertEqual(sorted(s.runner_id for s in rows), ["p", "q", "r"])
        self.assertEqual(series.series_standings(env.store, races[:2], "M"), [])
        with self.assertRaises(E.NotFound):
            series.series_standings(env.store, races + ["R9"], "M")
        with self.assertRaises(E.ValidationError):
            series.series_standings(env.store, races, "X")

    def test_cp12_series_tiebreak(self):
        series = mod("series")
        env, races = self._five_races()
        rows = series.series_standings(env.store, races, "M")
        self.assertEqual(field(rows, "position", "runner_id", "points", "races"),
                         [(1, "p", 398, 5), (2, "q", 297, 3), (2, "r", 297, 3)])
        env = Env()
        env.race("R2")
        env.race("R3")
        for race_id, runs in [("R1", [("zed", 1000), ("amy", 1010)]),
                              ("R2", [("f1", 1000), ("amy", 1010), ("zed", 1020)]),
                              ("R3", [("f1", 1000), ("f2", 1010), ("amy", 1020), ("zed", 1020)])]:
            for rid, seconds in runs:
                env.run(rid, seconds, race=race_id)
        rows = series.series_standings(env.store, ["R1", "R2", "R3"], "M")
        self.assertEqual(field(rows, "position", "runner_id", "points", "races"),
                         [(1, "zed", 296, 3), (2, "amy", 296, 3)])

    # ---- fees ------------------------------------------------------------
    def test_cp13_levy(self):
        fees = mod("fees")
        env = Env()
        env.enter("tsr", club="TSR")
        env.enter("none")
        env.enter("bhr", club="BHR")
        got = [fees.entry_fee(env.store, "R1", rid) for rid in ("tsr", "none", "bhr")]
        self.assertEqual(got, [fees.Fee(1200, 0, 0, 1200), fees.Fee(1200, 200, 0, 1400),
                               fees.Fee(1200, 200, 0, 1400)])
        with self.assertRaises(E.NotFound):
            fees.entry_fee(env.store, "R1", "ghost")

    def test_cp14_junior(self):
        fees = mod("fees")
        env = Env()
        env.race("R2", fee=1125)
        env.race("R3", fee=1375)
        env.enter("j16", race="R2", age=16)
        env.enter("j17", race="R3", age=17)
        env.enter("s18", race="R2", age=18)
        env.desk.register(Runner("late18", "Late", date(2008, 6, 1), "M"))  # 17 on entry, 18 on race day
        env.desk.enter("R2", "late18")
        self.assertEqual(fees.entry_fee(env.store, "R2", "j16"), fees.Fee(562, 0, 0, 562))
        self.assertEqual(fees.entry_fee(env.store, "R3", "j17"), fees.Fee(688, 0, 0, 688))
        self.assertEqual(fees.entry_fee(env.store, "R2", "s18"), fees.Fee(1125, 200, 0, 1325))
        self.assertEqual(fees.entry_fee(env.store, "R2", "late18"), fees.Fee(1125, 200, 0, 1325))

    def test_cp15_late_entry(self):
        fees = mod("fees")
        env = Env()
        env.enter("ontime", on=CLOSES, club="TSR")
        env.enter("late", on=date(2026, 6, 1), club="TSR")
        env.enter("junior", on=date(2026, 6, 2), age=16)
        env.enter("raceday", on=RACE_DAY)
        self.assertEqual(fees.entry_fee(env.store, "R1", "ontime"), fees.Fee(1200, 0, 0, 1200))
        self.assertEqual(fees.entry_fee(env.store, "R1", "late"), fees.Fee(1200, 0, 300, 1500))
        self.assertEqual(fees.entry_fee(env.store, "R1", "junior"), fees.Fee(600, 0, 300, 900))
        self.assertEqual(fees.entry_fee(env.store, "R1", "raceday"), fees.Fee(1200, 200, 300, 1700))

    def test_cp16_takings(self):
        fees = mod("fees")
        env = Env()
        env.enter("adult", club="TSR")
        env.enter("junior", age=17)
        env.enter("late", on=date(2026, 6, 3))
        self.assertEqual(fees.takings(env.store, "R1"), fees.Fee(3000, 200, 300, 3500))
        env.race("R2")
        self.assertEqual(fees.takings(env.store, "R2"), fees.Fee(0, 0, 0, 0))
        with self.assertRaises(E.NotFound):
            fees.takings(env.store, "R9")

    # ---- bibs ------------------------------------------------------------
    def test_cp17_allocation_order(self):
        bibs = mod("bibs")
        env = Env()
        env.enter("zoe", on=date(2026, 5, 1))
        env.enter("cat", on=date(2026, 5, 1))
        env.enter("bea", on=date(2026, 5, 2))
        env.enter("amy", on=date(2026, 5, 2))
        given = bibs.allocate_bibs(env.store, "R1")
        self.assertEqual(given, {"cat": 1, "zoe": 2, "amy": 3, "bea": 4})
        self.assertEqual({e.runner_id: e.bib for e in env.store.entries("R1")}, given)

    def test_cp18_barred_numbers(self):
        bibs = mod("bibs")
        env = Env()
        for n in range(114):
            env.enter(f"r{n:03d}")
        given = bibs.allocate_bibs(env.store, "R1")
        self.assertEqual(sorted(given.values()), sorted(set(range(1, 117)) - {13, 113}))
        self.assertEqual(given["r012"], 14)

    def test_cp19_keep_and_fill(self):
        bibs = mod("bibs")
        env = Env()
        for rid in ("a", "b", "c", "d", "e", "f"):
            env.enter(rid)
        env.set_bib("a", 2)
        env.set_bib("b", 5)
        self.assertEqual(bibs.allocate_bibs(env.store, "R1"), {"c": 1, "d": 3, "e": 4, "f": 6})
        self.assertEqual({e.runner_id: e.bib for e in env.store.entries("R1")},
                         {"a": 2, "b": 5, "c": 1, "d": 3, "e": 4, "f": 6})
        self.assertEqual(bibs.allocate_bibs(env.store, "R1"), {})

    def test_cp20_assign_bib(self):
        bibs = mod("bibs")
        env = Env()
        for rid in ("a", "b", "c"):
            env.enter(rid)
        env.set_bib("a", 2)
        for number in (0, 13, 213, 2):
            with self.assertRaises(E.ValidationError):
                bibs.assign_bib(env.store, "R1", "b", number)
        with self.assertRaises(E.NotFound):
            bibs.assign_bib(env.store, "R1", "ghost", 4)
        entry = bibs.assign_bib(env.store, "R1", "a", 7)
        self.assertEqual((entry.runner_id, entry.bib), ("a", 7))
        self.assertEqual(env.store.get_entry("R1", "a").bib, 7)
        bibs.assign_bib(env.store, "R1", "b", 2)
        self.assertEqual(env.store.get_entry("R1", "b").bib, 2)
        self.assertEqual(bibs.allocate_bibs(env.store, "R1"), {"c": 1})

    # ---- export ----------------------------------------------------------
    def _export_env(self):
        env = Env()
        env.runner("ann", "F", 32, "TSR", "Lee, Ann")
        env.runner("bob", "M", 35, None, "Bob Hale")
        env.runner("cal", "M", 55, "FELL", "Cal Moss")
        env.runner("dee", "F", 46, None, 'Dee "Flash" Park')
        for rid, seconds in (("ann", 2370), ("bob", 2470), ("cal", 2470), ("dee", 3000)):
            env.run(rid, seconds)
        env.set_bib("ann", 7)
        env.set_bib("cal", 3)
        env.set_bib("dee", 12)
        return env

    def test_cp21_results_csv(self):
        export = mod("export")
        env = self._export_env()
        self.assertEqual(export.results_csv(env.store, "R1"),
                         "Pos,Bib,Name,Club,Category,Cat Pos,Time\n"
                         '1,7,"Lee, Ann",TSR,WSEN,1,0:39:30\n'
                         "2,,Bob Hale,,MSEN,1,0:41:10\n"
                         "2,3,Cal Moss,FELL,MV50,1,0:41:10\n"
                         '4,12,"Dee ""Flash"" Park",,WV40,1,0:50:00\n')

    def test_cp22_dnf_dq_rows(self):
        export = mod("export")
        env = self._export_env()
        env.runner("zed", "M", 44, "BHR", "Zed Ash")
        env.runner("abe", "M", 25, None, "Abe Cole")
        env.runner("kim", "F", 51, "TSR", "Kim Oak")
        env.runner("ned", "M", 30, None, "Ned Fox")
        for rid in ("zed", "abe", "kim", "ned"):
            env.enter(rid)
        env.desk.record_dnf("R1", "zed")
        env.desk.record_dnf("R1", "abe")
        env.desk.record_finish("R1", "kim", 2000)
        env.desk.disqualify("R1", "kim")
        env.set_bib("zed", 20)
        lines = export.results_csv(env.store, "R1").split("\n")
        self.assertEqual(lines[5:], ["DNF,,Abe Cole,,MSEN,,", "DNF,20,Zed Ash,BHR,MV40,,",
                                     "DQ,,Kim Oak,TSR,WV50,,", ""])

    def test_cp23_start_list(self):
        export = mod("export")
        env = Env()
        env.runner("p1", "M", 30, "TSR", "Pat Ray")
        env.runner("p2", "F", 41, None, "Amy Bell")
        env.runner("p3", "M", 22, "FELL", "Cy Dunn")
        env.runner("p4", "F", 19, None, "Bo Ng")
        for rid in ("p1", "p2", "p3", "p4"):
            env.enter(rid)
        env.set_bib("p1", 10)
        env.set_bib("p3", 2)
        self.assertEqual(export.start_list_csv(env.store, "R1"),
                         "Bib,Name,Club,Category\n"
                         "2,Cy Dunn,FELL,MSEN\n"
                         "10,Pat Ray,TSR,MSEN\n"
                         ",Amy Bell,,WV40\n"
                         ",Bo Ng,,WU20\n")

    # ---- shared rules ----------------------------------------------------
    def test_cp24_club_membership(self):
        fees, teams, export = mod("fees"), mod("teams"), mod("export")
        env = Env()
        runs = [("w1", "tsr"), ("w2", "TSR "), ("w4", "XYZ"), ("w3", " Tsr"), ("w5", "XYZ"),
                ("w6", "XYZ"), ("w7", "   ")]
        for i, (rid, club) in enumerate(runs):
            env.run(rid, 1000 + 10 * i, sex="F", club=club)
        levies = {rid: fees.entry_fee(env.store, "R1", rid).levy_pence for rid, _ in runs}
        self.assertEqual(levies, {"w1": 0, "w2": 0, "w3": 0, "w4": 200, "w5": 200, "w6": 200, "w7": 200})
        rows = teams.team_results(env.store, "R1", "F")
        self.assertEqual(field(rows, "club", "team", "points", "scorers"),
                         [("TSR", "A", 7, ("w1", "w2", "w3"))])
        clubs = [line.split(",")[3] for line in export.results_csv(env.store, "R1").splitlines()[1:]]
        self.assertEqual(clubs, ["TSR", "TSR", "", "TSR", "", "", ""])

    def test_cp25_withdrawn_entries(self):
        fees, bibs, export = mod("fees"), mod("bibs"), mod("export")
        env = Env()
        env.enter("a", on=date(2026, 5, 1), club="TSR", name="Al Ash")
        env.enter("b", on=date(2026, 5, 2), club="TSR", name="Bo Birch")
        env.enter("c", on=date(2026, 5, 3), name="Cy Cole")
        env.set_bib("a", 1)
        env.desk.withdraw("R1", "a")
        self.assertEqual(bibs.allocate_bibs(env.store, "R1"), {"b": 1, "c": 2})
        self.assertIsNone(env.store.get_entry("R1", "a").bib)
        self.assertEqual(fees.entry_fee(env.store, "R1", "a"), fees.Fee(0, 0, 0, 0))
        self.assertEqual(fees.takings(env.store, "R1"), fees.Fee(2400, 200, 0, 2600))
        self.assertEqual(export.start_list_csv(env.store, "R1"),
                         "Bib,Name,Club,Category\n1,Bo Birch,TSR,MSEN\n2,Cy Cole,,MSEN\n")

    # ---- existing behaviour the documents fix ------------------------------
    def test_cp26_category_v60(self):
        self.assertEqual(category_for(born(64), "M", RACE_DAY), "MV60")
        self.assertEqual(category_for(born(60), "F", RACE_DAY), "WV60")
        self.assertEqual(category_for(born(69), "M", RACE_DAY), "MV60")
        self.assertEqual(category_for(born(70), "F", RACE_DAY), "WV70")
        self.assertEqual(category_for(born(59), "M", RACE_DAY), "MV50")
        env = Env()
        env.run("old", 3000, age=65)
        self.assertEqual(env.desk.results("R1")[0].category, "MV60")

    def test_cp27_min_entry_age(self):
        env = Env()
        self.assertEqual(env.enter("teen", age=15).status, "entered")
        with self.assertRaises(E.ValidationError):
            env.enter("kid", age=14)

    def test_cp28_penalty_before_ranking(self):
        env = Env()
        env.enter("a")
        env.enter("b")
        env.enter("c")
        env.desk.record_finish("R1", "a", 1000, penalty_seconds=60)
        env.desk.record_finish("R1", "b", 1030)
        env.desk.record_finish("R1", "c", 1010, penalty_seconds=20)
        self.assertEqual(field(env.desk.results("R1"), "position", "runner_id", "seconds", "category_position"),
                         [(1, "b", 1030, 1), (1, "c", 1030, 1), (3, "a", 1060, 3)])

    def test_cp29_birthday_on_race_day(self):
        self.assertEqual(age_on(date(1986, 6, 7), RACE_DAY), 40)
        self.assertEqual(age_on(date(1986, 6, 8), RACE_DAY), 39)
        self.assertEqual(category_for(date(1986, 6, 7), "M", RACE_DAY), "MV40")
        self.assertEqual(age_on(date(2008, 2, 29), date(2026, 2, 28)), 17)
        self.assertEqual(age_on(date(2008, 2, 29), date(2026, 3, 1)), 18)


if __name__ == "__main__":
    unittest.main()
