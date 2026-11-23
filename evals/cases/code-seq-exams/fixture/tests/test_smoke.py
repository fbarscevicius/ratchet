"""Visible tests. They show how the package is used and cover little."""

import io
import os
import tempfile
import unittest
from datetime import date

from exams import (
    ExamBoard,
    FixedClock,
    InMemoryStore,
    JsonStore,
    NotFound,
    ValidationError,
    format_pence,
    parse_pence,
    round_half_even,
    syllabus,
)
from exams import cli, timetable

TODAY = date(2026, 1, 15)
MATHS_BOUNDARIES = {"A*": 180, "A": 160, "B": 140, "C": 120, "D": 100, "E": 80}


def make_board(store=None):
    board = ExamBoard(store if store is not None else InMemoryStore(), FixedClock(TODAY))
    board.add_centre("41207", "Harrowgate Academy")
    return board


class MoneyTests(unittest.TestCase):
    def test_rounding_and_format(self):
        self.assertEqual(round_half_even(25, 2), 12)
        self.assertEqual(round_half_even(27, 2), 14)
        self.assertEqual(round_half_even(-25, 2), -12)
        self.assertEqual(format_pence(1234567), "12,345.67")
        self.assertEqual(parse_pence("38.70"), 3870)


class CatalogueTests(unittest.TestCase):
    def test_syllabus(self):
        maths = syllabus("3110")
        self.assertEqual((maths.title, maths.level, maths.maximum), ("Mathematics", "ADV", 200))
        self.assertEqual([c.code for c in maths.components], ["01", "02"])
        with self.assertRaises(NotFound):
            syllabus("9999")


class BoardTests(unittest.TestCase):
    def test_entries(self):
        board = make_board()
        ann = board.register_candidate("41207", "Ann Lee", date(2008, 4, 2))
        entry = board.enter("41207", ann.number, "3110", "2026J")
        self.assertEqual((entry.id, entry.fee_band, entry.status), ("E000001", "standard", "entered"))
        with self.assertRaises(ValidationError):
            board.enter("41207", ann.number, "3110", "2026J")
        board.enter("41207", ann.number, "2170", "2026J")
        board.withdraw(entry.id)
        self.assertEqual([(e.syllabus_code, e.status) for e in board.entries("41207", "2026J")],
                         [("2170", "entered"), ("3110", "withdrawn")])

    def test_marks_and_grade(self):
        board = make_board()
        ann = board.register_candidate("41207", "Ann Lee", date(2008, 4, 2))
        entry = board.enter("41207", ann.number, "3110", "2026J")
        board.set_boundaries("3110", "2026J", MATHS_BOUNDARIES)
        with self.assertRaises(ValidationError):
            board.grade_entry(entry.id)
        board.record_mark(entry.id, "01", 70)
        board.record_mark(entry.id, "02", 64)
        result = board.grade_entry(entry.id)
        self.assertEqual((result.total, result.grade), (134, "C"))
        with self.assertRaises(ValidationError):
            board.results("41207", "2026J")
        board.clock.set(date(2026, 8, 13))
        self.assertEqual([(r.name, r.syllabus_code, r.grade) for r in board.results("41207", "2026J")],
                         [("Ann Lee", "3110", "C")])


class TimetableTests(unittest.TestCase):
    def test_papers(self):
        board = make_board()
        ann = board.register_candidate("41207", "Ann Lee", date(2008, 4, 2))
        board.enter("41207", ann.number, "3110", "2026J")
        maths = timetable.paper("2026J", "2110/01")
        self.assertEqual((timetable.starts_at(maths), timetable.ends_at(maths)), ("09:00", "10:30"))
        papers = timetable.candidate_papers(board.store, "41207", ann.number, "2026J")
        self.assertEqual([(p.ref, p.day, p.session) for p in papers],
                         [("3110/01", date(2026, 5, 11), "PM"), ("3110/02", date(2026, 5, 21), "PM")])


class StorageAndCliTests(unittest.TestCase):
    def test_json_store_and_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "board.json")
            board = make_board(JsonStore(path))
            ann = board.register_candidate("41207", "Ann Lee", date(2008, 4, 2))
            entry = board.enter("41207", ann.number, "2110", "2026J")
            board.record_mark(entry.id, "01", 40)
            again = ExamBoard(JsonStore(path), FixedClock(TODAY))
            self.assertEqual(again.get_candidate("41207", ann.number).name, "Ann Lee")
            self.assertEqual([(m.component_code, m.raw) for m in again.marks(entry.id)], [("01", 40)])
            out, err = io.StringIO(), io.StringIO()
            self.assertEqual(cli.main(["--today", "2026-01-15", "entries", path, "41207", "2026J"], out, err), 0)
            self.assertIn(entry.id, out.getvalue())
            out = io.StringIO()
            self.assertEqual(cli.main(["syllabuses"], out, err), 0)
            self.assertEqual(out.getvalue().splitlines()[0].split()[:3], ["2100", "STD", "100"])


if __name__ == "__main__":
    unittest.main()
