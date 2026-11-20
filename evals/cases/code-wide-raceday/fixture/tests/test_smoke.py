"""Visible tests. They show how the package is used and cover little."""

import io
import os
import tempfile
import unittest
from datetime import date

from raceday import (
    Club,
    FixedClock,
    InMemoryStore,
    JsonStore,
    NotFound,
    Race,
    RaceDesk,
    Runner,
    ValidationError,
    category_for,
    format_pence,
    format_time,
    parse_pence,
    parse_time,
    round_half_even,
)
from raceday.cli import main
from raceday.importer import import_entries
from raceday.reports import race_report

TODAY = date(2026, 5, 1)
RACE_DAY = date(2026, 5, 17)


def make_desk(store=None):
    desk = RaceDesk(store if store is not None else InMemoryStore(), FixedClock(TODAY))
    desk.add_club(Club("TSR", "Tarnside Striders"))
    desk.add_race(Race("R1", "Tarn 10K", RACE_DAY, 10000, 1200, date(2026, 5, 10)))
    desk.register(Runner("ann", "Ann Lee", date(1994, 3, 2), "F", "TSR"))
    desk.register(Runner("bob", "Bob Hale", date(1990, 8, 20), "M"))
    desk.register(Runner("cal", "Cal Moss", date(1971, 1, 5), "M", "TSR"))
    return desk


class MoneyAndTimeTests(unittest.TestCase):
    def test_money(self):
        self.assertEqual(format_pence(123456), "1,234.56")
        self.assertEqual(parse_pence("12.5"), 1250)
        self.assertEqual(round_half_even(25, 10), 2)
        self.assertEqual(round_half_even(35, 10), 4)

    def test_times(self):
        self.assertEqual(parse_time("1:02:03"), 3723)
        self.assertEqual(parse_time("19:58"), 1198)
        self.assertEqual(format_time(1198), "0:19:58")
        with self.assertRaises(ValidationError):
            parse_time("1:2:3")


class CategoryTests(unittest.TestCase):
    def test_categories(self):
        self.assertEqual(category_for(date(1994, 3, 2), "F", RACE_DAY), "WSEN")
        self.assertEqual(category_for(date(1971, 1, 5), "M", RACE_DAY), "MV50")
        self.assertEqual(category_for(date(2009, 9, 1), "M", RACE_DAY), "MU20")


class EntryTests(unittest.TestCase):
    def test_enter_and_rules(self):
        desk = make_desk()
        entry = desk.enter("R1", "ann")
        self.assertEqual((entry.entered_on, entry.status, entry.bib), (TODAY, "entered", None))
        with self.assertRaises(ValidationError):
            desk.enter("R1", "ann")
        with self.assertRaises(NotFound):
            desk.enter("R1", "nobody")


class ResultTests(unittest.TestCase):
    def test_result_list(self):
        desk = make_desk()
        for runner in ("ann", "bob", "cal"):
            desk.enter("R1", runner)
        desk.record_finish("R1", "bob", "41:10")
        desk.record_finish("R1", "cal", 2470)
        desk.record_finish("R1", "ann", "0:39:30")
        rows = [(p.position, p.runner_id, p.seconds, p.category, p.category_position)
                for p in desk.results("R1")]
        self.assertEqual(rows, [(1, "ann", 2370, "WSEN", 1), (2, "bob", 2470, "MSEN", 1),
                                (2, "cal", 2470, "MV50", 1)])
        self.assertEqual(desk.summary("R1")["finished"], 3)

    def test_json_store_reopens(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "league.json")
            desk = make_desk(JsonStore(path))
            desk.enter("R1", "bob")
            desk.record_finish("R1", "bob", 2500)
            again = JsonStore(path)
            self.assertEqual(again.get_entry("R1", "bob").seconds, 2500)
            self.assertEqual(again.get_club("TSR").name, "Tarnside Striders")


class ImportAndReportTests(unittest.TestCase):
    def test_import(self):
        desk = make_desk()
        text = ("race,id,name,born_on,sex,club\n"
                "R1,dee,Dee Park,1988-11-30,f,\n"
                "R1,bob,Bob Hale,1990-08-20,M,\n")
        made = import_entries(desk, text)
        self.assertEqual([e.runner_id for e in made], ["dee", "bob"])
        self.assertEqual(desk.store.get_runner("dee").sex, "F")
        with self.assertRaises(ValidationError):
            import_entries(desk, "race,id,name\nR1,eve,Eve\n")

    def test_report(self):
        desk = make_desk()
        for runner in ("ann", "bob"):
            desk.enter("R1", runner)
        desk.record_finish("R1", "ann", 2370)
        desk.withdraw("R1", "bob")
        self.assertEqual(race_report(desk.store, "R1"),
                         "Tarn 10K, 2026-05-17, 10000 m\n"
                         "Entries: 2 (withdrawn 1)\n"
                         "Finishers: 1, DNF: 0, DQ: 0\n"
                         "Winners:\n"
                         "  WSEN Ann Lee 0:39:30\n")


class CliTests(unittest.TestCase):
    def test_time(self):
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(main(["time", "4000"], out=out, err=err), 0)
        self.assertEqual(out.getvalue(), "1:06:40\n")


if __name__ == "__main__":
    unittest.main()
