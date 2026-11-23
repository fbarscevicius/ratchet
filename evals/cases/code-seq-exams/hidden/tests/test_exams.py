"""Hidden checkpoint tests. Test names start with test_cpNN, NN is the checkpoint number."""

import importlib
import inspect
import io
import os
import tempfile
import unittest
from datetime import date

import exams.errors as E
from exams import cli
from exams.clock import FixedClock
from exams.service import ExamBoard
from exams.storage import InMemoryStore, JsonStore

TODAY = date(2026, 1, 15)
RESULTS_DAY = date(2026, 8, 13)
ADV = {"A*": 180, "A": 160, "B": 140, "C": 120, "D": 100, "E": 80}
STD = {"5": 80, "4": 65, "3": 50, "2": 35, "1": 20}
A, B = "41207", "52310"


def mod(name):
    """Import a module of a release inside the test, so a missing one fails only its own tests."""
    return importlib.import_module("exams." + name)


class Env:
    def __init__(self, today=TODAY, store=None):
        self.store = store if store is not None else InMemoryStore()
        self.clock = FixedClock(today)
        self.board = ExamBoard(self.store, self.clock)
        if store is None:
            self.board.add_centre(A, "Harrowgate Academy")
            self.board.add_centre(B, "Kelby College")

    def cand(self, name="Ann Lee", centre=A, arrangements=()):
        return self.board.register_candidate(centre, name, date(2008, 4, 2), arrangements).number

    def enter(self, number, syllabus, centre=A, series="2026J", on=None):
        if on is not None:
            self.clock.set(on)
        return self.board.enter(centre, number, syllabus, series).id

    def mark(self, entry_id, *raws):
        """Record raws in component order; None records an absence."""
        entry = self.board.get_entry(entry_id)
        codes = [c.code for c in mod("catalogue").syllabus(entry.syllabus_code).components]
        for code, raw in zip(codes, raws):
            if raw is None:
                self.board.record_mark(entry_id, code, None, absent=True)
            else:
                self.board.record_mark(entry_id, code, raw)

    def bounds(self, syllabus, series="2026J"):
        level = mod("catalogue").syllabus(syllabus).level
        self.board.set_boundaries(syllabus, series, ADV if level == "ADV" else STD)

    def graded(self, number, syllabus, *raws, centre=A):
        entry_id = self.enter(number, syllabus, centre)
        self.mark(entry_id, *raws)
        try:
            self.board.boundaries(syllabus, "2026J")
        except E.NotFound:
            self.bounds(syllabus)
        self.board.grade_entry(entry_id)
        return entry_id


def lines(invoice):
    return [(l.entry_id, l.code, l.amount_pence) for l in invoice.lines]


class Checkpoints(unittest.TestCase):
    # ---- release 1: existing code ------------------------------------------
    def test_cp01_fee_bands(self):
        env = Env()
        ann = env.cand()
        expected = [("2100", date(2026, 2, 21), "standard"), ("2110", date(2026, 2, 22), "late"),
                    ("2120", date(2026, 3, 31), "late"), ("2130", date(2026, 4, 1), "very_late"),
                    ("2140", date(2026, 5, 10), "very_late")]
        for syllabus, day, band in expected:
            entry_id = env.enter(ann, syllabus, on=day)
            self.assertEqual(env.board.get_entry(entry_id).fee_band, band, day)
        env.clock.set(date(2026, 5, 11))
        with self.assertRaises(E.EntryClosed):
            env.board.enter(A, ann, "2150", "2026J")

    def test_cp02_candidate_numbers(self):
        env = Env()
        numbers = [env.cand(f"Candidate {i}") for i in range(11)]
        self.assertEqual(numbers, [f"{i:04d}" for i in range(1, 12)])
        self.assertEqual([env.cand("Bo Kerr", B), env.cand("Cy Dunn", B)], ["0001", "0002"])
        self.assertEqual([c.number for c in env.board.candidates(A)], numbers)
        self.assertEqual(env.board.get_candidate(B, "0002").name, "Cy Dunn")

    def test_cp03_marks_validation(self):
        env = Env()
        ann = env.cand()
        maths = env.enter(ann, "3110")
        english = env.enter(ann, "2100")
        for bad in [("01", 101), ("01", -1), ("01", True), ("01", 5.0), ("03", 10), ("01", None)]:
            with self.assertRaises(E.ValidationError, msg=bad):
                env.board.record_mark(maths, *bad)
        with self.assertRaises(E.ValidationError):
            env.board.record_mark(maths, "01", 50, absent=True)
        self.assertEqual(env.board.record_mark(maths, "01", 100).raw, 100)
        self.assertEqual(env.board.record_mark(english, "02", 64).raw, 64)
        with self.assertRaises(E.ValidationError):
            env.board.record_mark(english, "02", 65)
        with self.assertRaises(E.ValidationError):
            env.board.record_mark(english, "01", 61)
        self.assertEqual([(m.component_code, m.raw) for m in env.board.marks(english)], [("02", 64)])

    def test_cp04_absent_everywhere_is_x(self):
        env = Env()
        ann = env.cand()
        absent = env.graded(ann, "3110", None, None)
        partly = env.graded(ann, "3160", None, 66)
        self.assertEqual((env.board.result(absent).total, env.board.result(absent).grade), (0, "X"))
        self.assertEqual((env.board.result(partly).total, env.board.result(partly).grade), (82, "E"))
        std = env.graded(ann, "2110", None, None)
        self.assertEqual(env.board.result(std).grade, "X")

    def test_cp05_results_order(self):
        env = Env()
        ann, bob = env.cand("Ann Lee"), env.cand("Bob Ray")
        env.graded(bob, "2110", 40, 48)
        env.graded(ann, "3110", 70, 64)
        env.graded(ann, "2110", 48, 64)
        env.clock.set(RESULTS_DAY)
        rows = env.board.results(A, "2026J")
        self.assertEqual([(r.candidate_number, r.name, r.syllabus_code, r.total, r.grade) for r in rows],
                         [(ann, "Ann Lee", "2110", 70, "4"), (ann, "Ann Lee", "3110", 134, "C"),
                          (bob, "Bob Ray", "2110", 55, "3")])

    def test_cp06_withdrawn_not_graded(self):
        env = Env()
        ann = env.cand()
        entry_id = env.enter(ann, "2110")
        env.mark(entry_id, 40, 48)
        env.bounds("2110")
        env.board.withdraw(entry_id)
        with self.assertRaises(E.ValidationError):
            env.board.grade_entry(entry_id)
        with self.assertRaises(E.NotFound):
            env.board.result(entry_id)
        env.graded(ann, "3110", 70, 64)
        env.clock.set(RESULTS_DAY)
        self.assertEqual([r.syllabus_code for r in env.board.results(A, "2026J")], ["3110"])

    # ---- release 1: invoices -------------------------------------------------
    def test_cp07_invoice_lines(self):
        env = Env()
        ann, bob = env.cand("Ann Lee"), env.cand("Bob Ray")
        a_maths = env.enter(ann, "3110", on=date(2026, 2, 10))
        a_french = env.enter(ann, "2170", on=date(2026, 3, 2))
        b_econ = env.enter(bob, "3160", on=date(2026, 1, 20))
        env.clock.set(date(2026, 2, 1))
        env.board.withdraw(b_econ)
        b_eng = env.enter(bob, "2100", on=date(2026, 4, 15))
        b_lit = env.enter(bob, "3100", on=date(2026, 4, 16))
        b_geog = env.enter(bob, "2150", on=date(2026, 4, 17))
        b_phys = env.enter(bob, "3150", on=date(2026, 2, 20))
        other = env.enter(env.cand("Cy Dunn", B), "3110", centre=B)
        env.clock.set(date(2026, 4, 30))
        invoice = env.board.issue_invoice(A, "2026J")
        self.assertEqual(lines(invoice), [
            (a_french, "E2170", 4510), (a_french, "LATE", 1800), (a_maths, "E3110", 11860),
            (b_eng, "E2100", 3870), (b_eng, "VLATE", 1935), (b_geog, "E2150", 4395),
            (b_geog, "VLATE", 2198), (b_lit, "E3100", 12135), (b_lit, "VLATE", 6068),
            (b_phys, "E3150", 12685)])
        self.assertEqual(invoice.total_pence, sum(l.amount_pence for l in invoice.lines))
        self.assertEqual((invoice.centre_number, invoice.series_code, invoice.issued_on),
                         (A, "2026J", date(2026, 4, 30)))
        self.assertNotIn(other, [l.entry_id for l in invoice.lines])
        self.assertEqual(invoice.lines[0].description, "French")

    def test_cp08_invoice_withdrawals(self):
        env = Env()
        ann = env.cand()
        on_deadline = env.enter(ann, "3110", on=date(2026, 2, 1))
        after = env.enter(ann, "3160", on=date(2026, 2, 1))
        late = env.enter(ann, "2110", on=date(2026, 3, 1))
        very_late = env.enter(ann, "2100", on=date(2026, 4, 2))
        env.clock.set(date(2026, 2, 21))
        env.board.withdraw(on_deadline)
        env.clock.set(date(2026, 3, 31))
        env.board.withdraw(after)
        env.board.withdraw(late)
        env.clock.set(date(2026, 4, 20))
        env.board.withdraw(very_late)
        self.assertEqual(lines(env.board.issue_invoice(A, "2026J")), [
            (very_late, "E2100", 3870), (very_late, "VLATE", 1935), (late, "E2110", 3870),
            (late, "LATE", 1800), (after, "E3160", 11945)])

    def test_cp09_invoice_numbers(self):
        env = Env()
        env.enter(env.cand(), "3110")
        first = env.board.issue_invoice(A, "2026J")
        second = env.board.issue_invoice(B, "2026J")
        third = env.board.issue_invoice(A, "2026J")
        self.assertEqual([first.number, second.number, third.number], ["INV-000001", "INV-000002", "INV-000003"])
        self.assertEqual((second.lines, second.total_pence), ((), 0))
        self.assertEqual(env.board.invoice("INV-000001"), first)
        self.assertEqual(lines(third), lines(first))
        with self.assertRaises(E.NotFound):
            env.board.invoice("INV-000009")
        with self.assertRaises(E.NotFound):
            env.board.issue_invoice("99999", "2026J")
        with self.assertRaises(E.NotFound):
            env.board.issue_invoice(A, "2030J")

    # ---- release 1: grade distribution ---------------------------------------
    def test_cp10_grade_distribution(self):
        env = Env()
        raws = [(85, 85), (80, 85), (75, 75), (60, 65), (65, 65), (70, 65), (25, 25), (None, None)]
        for i, pair in enumerate(raws):
            env.graded(env.cand(f"C{i}", A if i % 2 else B), "3110", *pair, centre=A if i % 2 else B)
        env.enter(env.cand("Ungraded"), "3110")
        gone = env.enter(env.cand("Gone"), "3110")
        env.board.withdraw(gone)
        env.graded(env.cand("Other"), "3160", 40, 40)
        rows = env.board.grade_distribution("3110", "2026J")
        self.assertEqual([(r.grade, r.count, r.cumulative_tenths) for r in rows], [
            ("A*", 0, 0), ("A", 2, 286), ("B", 1, 429), ("C", 3, 857), ("D", 0, 857), ("E", 0, 857),
            ("U", 1, 1000), ("X", 1, None)])
        empty = env.board.grade_distribution("2120", "2026J")
        self.assertEqual([(r.grade, r.count, r.cumulative_tenths) for r in empty],
                         [(g, 0, 0) for g in ("5", "4", "3", "2", "1", "U")] + [("X", 0, None)])
        with self.assertRaises(E.NotFound):
            env.board.grade_distribution("9999", "2026J")

    # ---- release 1: storage and command line ---------------------------------
    def test_cp11_json_boundaries_and_invoices(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "board.json")
            env = Env(store=JsonStore(path))
            env.board.add_centre(A, "Harrowgate Academy")
            entry_id = env.enter(env.cand(), "3110")
            env.mark(entry_id, 70, 64)
            env.bounds("3110")
            invoice = env.board.issue_invoice(A, "2026J")
            again = ExamBoard(JsonStore(path), FixedClock(TODAY))
            self.assertEqual(again.boundaries("3110", "2026J"), ADV)
            self.assertEqual(again.grade_entry(entry_id).grade, "C")
            self.assertEqual(again.invoice(invoice.number), invoice)
            self.assertEqual(again.issue_invoice(A, "2026J").number, "INV-000002")

    def test_cp12_cli_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "board.json")
            env = Env(store=JsonStore(path))
            env.board.add_centre(A, "Harrowgate Academy")
            ann, bob = env.cand("Ann Lee"), env.cand("Bob Ray")
            env.graded(bob, "2110", 40, 48)
            env.graded(ann, "3110", 70, 64)
            out, err = io.StringIO(), io.StringIO()
            code = cli.main(["--today", "2026-08-13", "results", path, A, "2026J"], out, err)
            self.assertEqual(code, 0, err.getvalue())
            self.assertEqual(out.getvalue().splitlines(),
                             ["0001  3110  134  C  Ann Lee", "0002  2110  55  3  Bob Ray"])
            out, err = io.StringIO(), io.StringIO()
            self.assertEqual(cli.main(["--today", "2026-08-12", "results", path, A, "2026J"], out, err), 1)
            self.assertEqual(out.getvalue(), "")
            self.assertTrue(err.getvalue().startswith("error:"))

    # ---- release 1: latent differences between code and documents -----------
    def test_cp13_board_argument_names(self):
        listed = {
            "add_centre": ["number", "name"],
            "register_candidate": ["centre_number", "name", "born_on", "arrangements"],
            "get_candidate": ["centre_number", "candidate_number"],
            "candidates": ["centre_number"],
            "enter": ["centre_number", "candidate_number", "syllabus_code", "series_code"],
            "withdraw": ["entry_id"], "get_entry": ["entry_id"],
            "entries": ["centre_number", "series_code"],
            "record_mark": ["entry_id", "component_code", "raw", "absent"],
            "marks": ["entry_id"],
            "set_boundaries": ["syllabus_code", "series_code", "boundaries"],
            "boundaries": ["syllabus_code", "series_code"],
            "grade_entry": ["entry_id"], "result": ["entry_id"],
            "results": ["centre_number", "series_code"],
        }
        found = {name: list(inspect.signature(getattr(ExamBoard, name)).parameters)[1:] for name in listed}
        self.assertEqual(found, listed)

    def test_cp14_component_maxima(self):
        env = Env()
        ann = env.cand()
        physics = env.enter(ann, "3150")
        with self.assertRaises(E.ValidationError):
            env.board.record_mark(physics, "02", 101)
        env.mark(physics, 55, 50, 30)
        env.bounds("3150")
        self.assertEqual(env.board.grade_entry(physics).total, 100)

    def test_cp15_weighted_marks_rounded_each(self):
        env = Env()
        ann = env.cand()
        economics = env.graded(ann, "3160", 41, 42)
        further = env.graded(ann, "3120", 61, 62)
        self.assertEqual(env.board.result(economics).total, 103)
        self.assertEqual(env.board.result(further).total, 103)

    def test_cp16_boundary_reached(self):
        env = Env()
        ann = env.cand()
        on_a = env.graded(ann, "3110", 80, 80)
        on_e = env.graded(ann, "3160", 32, 32)
        on_5 = env.graded(ann, "2110", 64, 64)
        self.assertEqual([env.board.result(e).grade for e in (on_a, on_e, on_5)], ["A", "E", "5"])


    # ---- release 2: enquiries about results ----------------------------------
    def test_cp17_review_requests(self):
        env = Env()
        ann, bob = env.cand("Ann Lee"), env.cand("Bob Ray")
        maths = env.graded(ann, "3110", 70, 64)
        computing = env.graded(ann, "3170", 100, 50)
        absent = env.graded(ann, "3160", None, None)
        std = env.graded(ann, "2110", 40, 48)
        partly = env.graded(ann, "3130", None, 55, 30)
        further = env.graded(bob, "3120", 72, 84)
        chem = env.graded(bob, "3140", 70, 70, 40)
        ungraded = env.enter(bob, "2120")
        env.clock.set(date(2026, 8, 12))
        with self.assertRaises(E.ValidationError):
            env.board.request_review(maths, "ER2", ("01",))
        env.clock.set(RESULTS_DAY)
        first = env.board.request_review(maths, "ER2", ("02", "01"))
        self.assertEqual((first.id, first.entry_id, first.service, first.component_codes, first.requested_on,
                          first.fee_pence, first.old_grade, first.status, first.new_grade, first.fee_waived,
                          first.completed_on),
                         ("Q000001", maths, "ER2", ("01", "02"), RESULTS_DAY, 9520, "C", "open", None, False, None))
        second = env.board.request_review(computing, "ER1")
        self.assertEqual((second.id, second.component_codes, second.fee_pence), ("Q000002", ("01", "02"), 1240))
        third = env.board.request_review(partly, "ER1")
        self.assertEqual((third.component_codes, third.fee_pence), (("02", "03"), 1240))
        bad = [(maths, "ER2", ("01",)), (further, "ER9", ("01",)), (absent, "ER1", ()),
               (ungraded, "ER1", ()), (std, "ER2P", ("01",)), (std, "ER1", ("01",)), (std, "ER2", ()),
               (std, "ER2", ("01", "01")), (std, "ER2", ("05",)), (chem, "ER3", ("03",))]
        for args in bad:
            with self.assertRaises(E.ValidationError, msg=args):
                env.board.request_review(*args)
        env.clock.set(date(2026, 8, 23))
        self.assertEqual(env.board.request_review(further, "ER2P", ("01",)).fee_pence, 6310)
        self.assertEqual([q.id for q in env.board.enquiries(further)], ["Q000004"])
        env.clock.set(date(2026, 8, 24))
        with self.assertRaises(E.ValidationError):
            env.board.request_review(chem, "ER2P", ("01",))
        env.clock.set(date(2026, 9, 12))
        self.assertEqual(env.board.request_review(std, "ER3", ("01", "02")).fee_pence, 2980)
        env.clock.set(date(2026, 9, 13))
        with self.assertRaises(E.ValidationError):
            env.board.request_review(chem, "ER2", ("01",))
        self.assertEqual(len(env.board.enquiries()), 5)

    def test_cp18_review_regrade(self):
        env = Env()
        ann, bob = env.cand("Ann Lee"), env.cand("Bob Ray")
        maths = env.graded(ann, "3110", 70, 64)
        bobs = env.graded(bob, "3110", 80, 85)
        same = env.graded(bob, "3160", 60, 64)
        env.clock.set(date(2026, 8, 20))
        up = env.board.request_review(maths, "ER2P", ("02",))
        down = env.board.request_review(bobs, "ER2", ("01", "02"))
        clerical = env.board.request_review(same, "ER1")
        env.clock.set(date(2026, 8, 25))
        with self.assertRaises(E.ValidationError):
            env.board.complete_review(up.id, {"01": 75})
        with self.assertRaises(E.ValidationError):
            env.board.complete_review(up.id, {"02": 101})
        self.assertEqual(env.board.result(maths).total, 134)
        done = env.board.complete_review(up.id, {"02": 71})
        self.assertEqual((done.status, done.new_grade, done.completed_on), ("completed", "B", date(2026, 8, 25)))
        self.assertEqual((env.board.result(maths).total, env.board.result(maths).grade,
                          env.board.result(maths).graded_on), (141, "B", date(2026, 8, 25)))
        self.assertEqual([m.raw for m in env.board.marks(maths)], [70, 71])
        lowered = env.board.complete_review(down.id, {"01": 70})
        self.assertEqual((lowered.old_grade, lowered.new_grade), ("A", "B"))
        self.assertEqual(env.board.result(bobs).total, 155)
        unchanged = env.board.complete_review(clerical.id, {})
        self.assertEqual((unchanged.new_grade, env.board.result(same).total), ("B", 155))
        with self.assertRaises(E.ValidationError):
            env.board.complete_review(up.id, {})
        with self.assertRaises(E.ValidationError):
            env.board.record_mark(maths, "01", 90)
        self.assertEqual([(r.syllabus_code, r.grade) for r in env.board.results(A, "2026J")],
                         [("3110", "B"), ("3110", "B"), ("3160", "B")])

    def test_cp19_review_fee_waiver(self):
        env = Env()
        ann = env.cand()
        maths = env.graded(ann, "3110", 70, 64)
        econ = env.graded(ann, "3160", 44, 40)
        env.clock.set(date(2026, 8, 20))
        script = env.board.request_review(maths, "ER3", ("01", "02"))
        with self.assertRaises(E.ValidationError):
            env.board.complete_review(script.id, {"01": 80})
        copied = env.board.complete_review(script.id, {})
        self.assertEqual((copied.new_grade, copied.fee_waived, copied.status), ("C", False, "completed"))
        self.assertEqual(env.board.result(maths).graded_on, TODAY)
        changed = env.board.request_review(maths, "ER2", ("01",))
        self.assertTrue(env.board.complete_review(changed.id, {"01": 77}).fee_waived)
        kept = env.board.request_review(econ, "ER2", ("02",))
        result = env.board.complete_review(kept.id, {"02": 44})
        self.assertEqual((result.old_grade, result.new_grade, result.fee_waived), ("D", "D", False))
        self.assertEqual(env.board.result(econ).total, 110)

    def test_cp20_invoice_enquiry_lines(self):
        env = Env()
        ann, bob = env.cand("Ann Lee"), env.cand("Bob Ray")
        maths = env.graded(ann, "3110", 70, 64)
        econ = env.graded(bob, "3160", 64, 66)
        std = env.graded(bob, "2110", 40, 48)
        other = env.graded(env.cand("Cy Dunn", B), "3110", 70, 64, centre=B)
        env.clock.set(date(2026, 8, 20))
        waived = env.board.request_review(maths, "ER2", ("01",))
        env.board.complete_review(waived.id, {"01": 77})
        env.board.request_review(other, "ER1")
        clerical = env.board.request_review(std, "ER1")
        script = env.board.request_review(econ, "ER3", ("01", "02"))
        env.board.complete_review(script.id, {})
        invoice = env.board.issue_invoice(A, "2026J")
        self.assertEqual(lines(invoice), [
            (maths, "E3110", 11860), (std, "E2110", 3870), (econ, "E3160", 11945),
            (std, "ER1", 1240), (econ, "ER3", 2980)])
        self.assertEqual(invoice.total_pence, 11860 + 3870 + 11945 + 1240 + 2980)
        env.board.complete_review(clerical.id, {"02": 80})
        self.assertEqual(lines(env.board.issue_invoice(A, "2026J"))[3:], [(econ, "ER3", 2980)])

    def test_cp21_distribution_by_centre(self):
        env = Env()
        a1 = env.graded(env.cand("A1"), "3110", 85, 85)
        env.graded(env.cand("A2"), "3110", 60, 65)
        env.graded(env.cand("A3"), "3110", None, None)
        env.graded(env.cand("B1", B), "3110", 75, 75, centre=B)
        rows = env.board.grade_distribution("3110", "2026J", A)
        self.assertEqual([(r.grade, r.count, r.cumulative_tenths) for r in rows], [
            ("A*", 0, 0), ("A", 1, 500), ("B", 0, 500), ("C", 1, 1000), ("D", 0, 1000), ("E", 0, 1000),
            ("U", 0, 1000), ("X", 1, None)])
        env.clock.set(RESULTS_DAY)
        review = env.board.request_review(a1, "ER2", ("01",))
        env.board.complete_review(review.id, {"01": 70})
        everyone = env.board.grade_distribution("3110", "2026J")
        self.assertEqual([(r.grade, r.count) for r in everyone][:4], [("A*", 0), ("A", 0), ("B", 2), ("C", 1)])
        self.assertEqual(env.board.grade_distribution("3110", "2026J", centre_number=B)[2].count, 1)
        with self.assertRaises(E.NotFound):
            env.board.grade_distribution("3110", "2026J", "99999")

    # ---- release 2: moderation -----------------------------------------------
    def test_cp22_moderation_sample(self):
        env = Env()
        four = []
        for name, raw in [("P", 22), ("Q", 36), ("R", 15), ("S", 36)]:
            entry_id = env.enter(env.cand(name), "2150")
            env.board.record_mark(entry_id, "02", raw)
            four.append(env.board.get_entry(entry_id).candidate_number)
        absent = env.enter(env.cand("T"), "2150")
        env.board.record_mark(absent, "02", None, absent=True)
        gone = env.enter(env.cand("U"), "2150")
        env.board.withdraw(gone)
        self.assertEqual(env.board.moderation_sample(A, "2026J", "2150", "02"),
                         [four[1], four[3], four[0], four[2]])
        for args in [("2150", "01"), ("2150", "05"), ("2110", "01")]:
            with self.assertRaises(E.ValidationError, msg=args):
                env.board.moderation_sample(A, "2026J", *args)
        with self.assertRaises(E.NotFound):
            env.board.moderation_sample("99999", "2026J", "2150", "02")
        env.enter(env.cand("V"), "2150")
        with self.assertRaises(E.ValidationError):
            env.board.moderation_sample(A, "2026J", "2150", "02")
        for size, syllabus, expected in [(12, "2160", [0, 1, 2, 4, 5, 6, 7, 9, 10, 11]),
                                         (11, "3100", [0, 1, 2, 3, 4, 6, 7, 8, 9, 10]),
                                         (31, "3170", [0, 2, 4, 6, 9, 11, 13, 15, 17, 19, 21, 24, 26, 28, 30])]:
            centre = B if syllabus == "3170" else A
            ordered = []
            for i in range(size):
                entry_id = env.enter(env.cand(f"{syllabus}-{i}", centre), syllabus, centre=centre)
                code = "02" if syllabus != "3100" else "03"
                env.board.record_mark(entry_id, code, 45 - i if syllabus != "3170" else 60 - i)
                ordered.append(env.board.get_entry(entry_id).candidate_number)
            code = "02" if syllabus != "3100" else "03"
            self.assertEqual(env.board.moderation_sample(centre, "2026J", syllabus, code),
                             [ordered[p] for p in expected], syllabus)

    def test_cp23_moderation_adjustment(self):
        env = Env()
        geog = []
        for raw in (36, 30, 22, 15):
            entry_id = env.enter(env.cand(f"G{raw}"), "2150")
            env.board.record_mark(entry_id, "01", 75)
            env.board.record_mark(entry_id, "02", raw)
            geog.append(entry_id)
        numbers = [env.board.get_entry(e).candidate_number for e in geog]
        env.clock.set(date(2026, 6, 20))
        with self.assertRaises(E.ValidationError):
            env.board.record_moderation(A, "2026J", "2150", "02", dict(zip(numbers[:3], (33, 26, 21))))
        with self.assertRaises(E.ValidationError):
            env.board.record_moderation(A, "2026J", "2150", "02", dict(zip(numbers, (33, 26, 21, 41))))
        moderation = env.board.record_moderation(A, "2026J", "2150", "02", dict(zip(numbers, (33, 26, 21, 13))))
        self.assertEqual((moderation.centre_number, moderation.series_code, moderation.syllabus_code,
                          moderation.component_code, moderation.sample, moderation.adjustment,
                          moderation.moderated_on), (A, "2026J", "2150", "02", tuple(numbers), -2, date(2026, 6, 20)))
        env.clock.set(TODAY)
        marks = [env.board.marks(e)[1] for e in geog]
        self.assertEqual([(m.raw, m.centre_raw) for m in marks], [(34, 36), (28, 30), (20, 22), (13, 15)])
        self.assertIsNone(env.board.marks(geog[0])[0].centre_raw)
        with self.assertRaises(E.ValidationError):
            env.board.record_moderation(A, "2026J", "2150", "02", dict(zip(numbers, (33, 26, 21, 13))))
        with self.assertRaises(E.ValidationError):
            env.board.record_mark(geog[0], "02", 40)
        env.board.record_mark(geog[0], "01", 60)
        env.bounds("2150")
        self.assertEqual(env.board.grade_entry(geog[1]).total, 70 + 21)
        history = [env.enter(env.cand(f"H{raw}"), "2160") for raw in (40, 30)]
        for entry_id, raw in zip(history, (40, 30)):
            env.board.record_mark(entry_id, "02", raw)
        h_numbers = [env.board.get_entry(e).candidate_number for e in history]
        self.assertEqual(env.board.record_moderation(A, "2026J", "2160", "02",
                                                     dict(zip(h_numbers, (42, 28)))).adjustment, 0)
        self.assertEqual([(env.board.marks(e)[0].raw, env.board.marks(e)[0].centre_raw) for e in history],
                         [(40, 40), (30, 30)])
        computing = [env.enter(env.cand(f"C{raw}", B), "3170", centre=B) for raw in (68, 66, 10)]
        for entry_id, raw in zip(computing, (68, 66, 10)):
            env.board.record_mark(entry_id, "02", raw)
        c_numbers = [env.board.get_entry(e).candidate_number for e in computing]
        self.assertEqual(env.board.record_moderation(B, "2026J", "3170", "02",
                                                     dict(zip(c_numbers, (70, 70, 20)))).adjustment, 5)
        self.assertEqual([env.board.marks(e)[0].raw for e in computing], [70, 70, 15])
        literature = [env.enter(env.cand(f"L{raw}", B), "3100", centre=B) for raw in (40, 3)]
        for entry_id, raw in zip(literature, (40, 3)):
            env.board.record_mark(entry_id, "03", raw)
        l_numbers = [env.board.get_entry(e).candidate_number for e in literature]
        self.assertEqual(env.board.record_moderation(B, "2026J", "3100", "03",
                                                     dict(zip(l_numbers, (30, 0)))).adjustment, -6)
        self.assertEqual([env.board.marks(e)[0].raw for e in literature], [34, 0])
        graded = env.graded(env.cand("Done", B), "2150", 60, 30, centre=B)
        with self.assertRaises(E.ValidationError):
            env.board.record_moderation(B, "2026J", "2150", "02", {env.board.get_entry(graded).candidate_number: 30})

    # ---- release 2: timetable, syllabuses, command line, storage ---------------
    def test_cp24_timetable_withdrawn(self):
        timetable = mod("timetable")
        env = Env()
        ann = env.cand()
        env.enter(ann, "2130")
        econ = env.enter(ann, "3160")
        french = env.enter(ann, "2170")
        self.assertEqual(len(timetable.clashes(env.store, A, ann, "2026J")), 1)
        env.board.withdraw(econ)
        env.board.withdraw(french)
        self.assertEqual([p.ref for p in timetable.candidate_papers(env.store, A, ann, "2026J")],
                         ["2130/01", "2130/03"])
        self.assertEqual(timetable.clashes(env.store, A, ann, "2026J"), [])
        self.assertEqual(timetable.daily_minutes(env.store, A, ann, "2026J", date(2026, 5, 18)), 105)
        self.assertEqual(timetable.daily_minutes(env.store, A, ann, "2026J", date(2026, 5, 14)), 0)

    def test_cp25_new_syllabuses(self):
        catalogue, timetable = mod("catalogue"), mod("timetable")
        art, psych = catalogue.syllabus("2180"), catalogue.syllabus("3180")
        self.assertEqual((art.title, art.level, [(c.code, c.title, c.kind, c.max_mark, c.weighted_max)
                                                 for c in art.components]),
                         ("Art and Design", "STD", [("01", "Externally set task", "practical", 80, 40),
                                                    ("02", "Portfolio", "coursework", 120, 60)]))
        self.assertEqual((psych.title, psych.level, psych.maximum,
                          [(c.code, c.kind, c.max_mark) for c in psych.components]),
                         ("Psychology", "ADV", 200, [("01", "written", 96), ("02", "written", 96)]))
        self.assertEqual([(p.ref, p.session, p.minutes) for p in timetable.papers_on("2026J", date(2026, 5, 14))],
                         [("2170/01", "AM", 45), ("2170/02", "PM", 60), ("3180/01", "PM", 120)])
        self.assertEqual((timetable.paper("2026J", "3180/02").day, timetable.paper("2026J", "2180/01").minutes),
                         (date(2026, 6, 5), 180))
        env = Env()
        ann = env.cand()
        art_entry = env.enter(ann, "2180")
        psych_entry = env.graded(ann, "3180", 48, 72)
        self.assertEqual(env.board.result(psych_entry).total, 125)
        self.assertEqual(lines(env.board.issue_invoice(A, "2026J")),
                         [(art_entry, "E2180", 5230), (psych_entry, "E3180", 11945)])
        self.assertEqual([p.ref for p in timetable.candidate_papers(env.store, A, ann, "2026J")],
                         ["3180/01", "3180/02", "2180/01"])

    def test_cp26_cli_timetable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "board.json")
            env = Env(store=JsonStore(path))
            env.board.add_centre(A, "Harrowgate Academy")
            ann = env.cand()
            env.enter(ann, "2130")
            env.enter(ann, "3160")
            out, err = io.StringIO(), io.StringIO()
            code = cli.main(["--today", "2026-05-01", "timetable", path, A, ann, "2026J"], out, err)
            self.assertEqual(code, 0, err.getvalue())
            self.assertEqual(out.getvalue().splitlines(), [
                "2026-05-18  AM  09:00  10:45  2130/01", "2026-05-18  AM  09:00  11:15  3160/01",
                "2026-06-03  AM  09:00  11:15  3160/02", "2026-06-04  AM  09:00  10:00  2130/03",
                "CLASH  2026-05-18  AM  2130/01 3160/01"])
            out, err = io.StringIO(), io.StringIO()
            self.assertEqual(cli.main(["timetable", path, A, "0042", "2026J"], out, err), 1)
            self.assertEqual(out.getvalue(), "")

    def test_cp27_json_release2(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "board.json")
            env = Env(store=JsonStore(path))
            env.board.add_centre(A, "Harrowgate Academy")
            ann = env.cand()
            maths = env.graded(ann, "3110", 70, 64)
            geog = env.enter(ann, "2150")
            env.board.record_mark(geog, "02", 30)
            env.board.record_moderation(A, "2026J", "2150", "02", {ann: 36})
            env.clock.set(RESULTS_DAY)
            enquiry = env.board.request_review(maths, "ER2", ("02",))
            env.board.complete_review(enquiry.id, {"02": 71})
            again = ExamBoard(JsonStore(path), FixedClock(RESULTS_DAY))
            self.assertEqual(again.enquiries(), env.board.enquiries())
            self.assertEqual([(m.raw, m.centre_raw) for m in again.marks(geog)], [(36, 30)])
            with self.assertRaises(E.ValidationError):
                again.record_moderation(A, "2026J", "2150", "02", {ann: 36})
            with self.assertRaises(E.ValidationError):
                again.record_mark(geog, "02", 20)
            self.assertEqual(again.request_review(maths, "ER1").id, "Q000002")
            self.assertEqual(again.result(maths).grade, "B")

    # ---- release 2: latent differences between code and documents -----------
    def test_cp28_timetable_argument_names(self):
        timetable = mod("timetable")
        listed = {
            "paper": ["series_code", "ref"],
            "papers_on": ["series_code", "day"],
            "starts_at": ["paper"], "ends_at": ["paper"],
            "candidate_papers": ["store", "centre_number", "candidate_number", "series_code"],
            "clashes": ["store", "centre_number", "candidate_number", "series_code"],
            "daily_minutes": ["store", "centre_number", "candidate_number", "series_code", "day"],
            "long_days": ["store", "centre_number", "candidate_number", "series_code"],
        }
        found = {name: list(inspect.signature(getattr(timetable, name)).parameters) for name in listed}
        self.assertEqual(found, listed)

    def test_cp29_paper_lengths(self):
        timetable = mod("timetable")
        listed = {
            "2100/01": 105, "3110/01": 120, "2110/01": 90, "3150/01": 120, "2120/01": 105, "3100/01": 135,
            "2170/01": 45, "2170/02": 60, "3130/01": 120, "2150/01": 120, "2130/01": 105, "3160/01": 135,
            "3140/01": 120, "2140/01": 105, "3120/01": 120, "2100/02": 105, "3170/01": 150, "2160/01": 120,
            "3110/02": 120, "2110/02": 90, "3130/02": 120, "2170/03": 75, "3150/02": 120, "3100/02": 135,
            "3140/02": 120, "3160/02": 135, "3120/02": 120, "2120/03": 60, "2130/03": 60, "2140/03": 60,
            "3130/03": 150, "3140/03": 150, "3150/03": 150,
        }
        self.assertEqual({ref: timetable.paper("2026J", ref).minutes for ref in listed}, listed)
        self.assertEqual(timetable.ends_at(timetable.paper("2026J", "3130/02")), "15:30")

    def test_cp30_long_day_boundary(self):
        timetable = mod("timetable")
        env = Env()
        ann, bob = env.cand("Ann Lee"), env.cand("Bob Ray")
        env.enter(ann, "2120")
        env.enter(ann, "3100")
        for syllabus in ("2130", "3160", "3140"):
            env.enter(bob, syllabus)
        self.assertEqual(timetable.daily_minutes(env.store, A, ann, "2026J", date(2026, 5, 13)), 240)
        self.assertEqual(timetable.long_days(env.store, A, ann, "2026J"), [])
        self.assertEqual(timetable.long_days(env.store, A, bob, "2026J"), [date(2026, 5, 18)])

    # ---- release 3: special consideration --------------------------------------
    def test_cp31_consideration_uplift(self):
        env = Env()
        ann = env.cand()
        maths = env.graded(ann, "3110", 70, 65)
        biology = env.enter(ann, "3130")
        env.mark(biology, 100, 108, 59)
        computing = env.enter(ann, "3170")
        env.mark(computing, 100, 50)
        econ = env.enter(ann, "3160")
        env.mark(econ, None, 62)
        for syllabus in ("3130", "3170", "3160"):
            env.bounds(syllabus)
        env.clock.set(date(2026, 6, 10))
        granted = env.board.apply_consideration(maths, "SC05")
        self.assertEqual((granted.entry_id, granted.reason_code, granted.percent, granted.granted_on),
                         (maths, "SC05", 3, date(2026, 6, 10)))
        self.assertEqual((env.board.result(maths).total, env.board.result(maths).grade,
                          env.board.result(maths).graded_on), (141, "B", date(2026, 6, 10)))
        self.assertEqual([m.raw for m in env.board.marks(maths)], [70, 65])
        env.board.apply_consideration(biology, "SC03")
        env.board.apply_consideration(computing, "SC01")
        env.board.apply_consideration(econ, "SC02")
        with self.assertRaises(E.NotFound):
            env.board.result(biology)
        self.assertEqual(env.board.grade_entry(biology).total, 76 + 80 + 40)
        self.assertEqual(env.board.grade_entry(computing).total, 107 + 43)
        self.assertEqual(env.board.grade_entry(econ).total, 82)

    def test_cp32_consideration_rules(self):
        env = Env()
        ann = env.cand()
        maths = env.graded(ann, "3110", 70, 65)
        econ = env.graded(ann, "3160", 44, 40)
        absent = env.graded(ann, "3120", None, None)
        gone = env.enter(ann, "2110")
        env.board.withdraw(gone)
        with self.assertRaises(E.NotFound):
            env.board.consideration(maths)
        for day in (date(2026, 5, 10), RESULTS_DAY):
            env.clock.set(day)
            with self.assertRaises(E.ValidationError, msg=day):
                env.board.apply_consideration(maths, "SC05")
        env.clock.set(date(2026, 5, 11))
        with self.assertRaises(E.ValidationError):
            env.board.apply_consideration(maths, "SC99")
        with self.assertRaises(E.ValidationError):
            env.board.apply_consideration(gone, "SC05")
        with self.assertRaises(E.NotFound):
            env.board.apply_consideration("E999999", "SC05")
        env.board.apply_consideration(econ, "SC14")
        env.board.apply_consideration(econ, "SC10")
        self.assertEqual(env.board.consideration(econ).reason_code, "SC10")
        for weaker in ("SC13", "SC11"):
            with self.assertRaises(E.ValidationError, msg=weaker):
                env.board.apply_consideration(econ, weaker)
        env.clock.set(date(2026, 8, 12))
        self.assertEqual(env.board.apply_consideration(econ, "SC02").percent, 5)
        self.assertEqual(env.board.result(econ).total, 60 + 55)
        env.board.apply_consideration(maths, "SC05")
        env.board.apply_consideration(absent, "SC01")
        self.assertEqual(env.board.result(absent).grade, "X")
        env.clock.set(RESULTS_DAY)
        review = env.board.request_review(maths, "ER2", ("02",))
        self.assertEqual(review.old_grade, "B")
        done = env.board.complete_review(review.id, {"02": 61})
        self.assertEqual((done.new_grade, env.board.result(maths).total), ("C", 137))
        self.assertEqual(env.board.consideration(maths).reason_code, "SC05")

    # ---- release 3: certificates ---------------------------------------------
    def test_cp33_certificates(self):
        env = Env()
        ann, bob = env.cand("Ann Lee"), env.cand("Bob Ray")
        env.graded(ann, "3110", 70, 64)
        env.graded(ann, "2110", 40, 48)
        env.graded(ann, "3160", 25, 25)
        env.graded(ann, "3120", None, None)
        env.enter(ann, "2120")
        gone = env.enter(ann, "2130")
        env.board.withdraw(gone)
        env.graded(bob, "3110", 20, 20)
        env.clock.set(date(2026, 9, 23))
        with self.assertRaises(E.ValidationError):
            env.board.certificate(A, ann, "2026J")
        env.clock.set(date(2026, 9, 24))
        cert = env.board.certificate(A, ann, "2026J")
        self.assertEqual((cert.number, cert.centre_number, cert.candidate_number, cert.name, cert.series_code,
                          cert.issued_on, cert.status), ("CERT-000001", A, ann, "Ann Lee", "2026J",
                                                         date(2026, 9, 24), "issued"))
        self.assertEqual([(l.syllabus_code, l.title, l.level, l.grade) for l in cert.lines],
                         [("3110", "Mathematics", "ADV", "C"), ("2110", "Mathematics", "STD", "3")])
        env.clock.set(date(2026, 10, 1))
        self.assertEqual(env.board.certificate(A, ann, "2026J"), cert)
        self.assertEqual(env.board.certificates(A, ann, "2026J"), [cert])
        with self.assertRaises(E.ValidationError):
            env.board.certificate(A, bob, "2026J")
        with self.assertRaises(E.NotFound):
            env.board.certificate(A, "0042", "2026J")

    def test_cp34_certificate_changes(self):
        env = Env()
        ann = env.cand()
        maths = env.graded(ann, "3110", 70, 65)
        english = env.graded(ann, "2100", 31, 32)
        env.clock.set(date(2026, 9, 24))
        first = env.board.certificate(A, ann, "2026J")
        env.board.set_boundaries("3110", "2026J", {"A*": 190, "A": 170, "B": 130, "C": 110, "D": 90, "E": 70})
        env.board.grade_entry(maths)
        env.clock.set(date(2026, 9, 30))
        second = env.board.certificate(A, ann, "2026J")
        self.assertEqual((second.number, second.issued_on, [l.grade for l in second.lines]),
                         ("CERT-000002", date(2026, 9, 30), ["B", "3"]))
        self.assertEqual([(c.number, c.status) for c in env.board.certificates(A, ann, "2026J")],
                         [("CERT-000001", "cancelled"), ("CERT-000002", "issued")])
        with self.assertRaises(E.ValidationError):
            env.board.replace_certificate(first.number)
        copy = env.board.replace_certificate(second.number)
        self.assertEqual((copy.number, copy.status, copy.lines), ("CERT-000003", "issued", second.lines))
        self.assertEqual([c.status for c in env.board.certificates(A, ann, "2026J")],
                         ["cancelled", "replaced", "issued"])
        self.assertEqual(env.board.certificate(A, ann, "2026J").number, "CERT-000003")
        with self.assertRaises(E.NotFound):
            env.board.replace_certificate("CERT-000099")
        invoice = env.board.issue_invoice(A, "2026J")
        self.assertEqual(lines(invoice), [(english, "E2100", 3870), (maths, "E3110", 11860), (None, "CERTR", 3800)])
        self.assertEqual(invoice.lines[-1].description, "Replacement certificate")
        self.assertEqual(lines(env.board.issue_invoice(B, "2026J")), [])

    # ---- release 3: the amended withdrawal rule --------------------------------
    def test_cp35_withdrawal_half_fee(self):
        env = Env()
        ann = env.cand()
        on_deadline = env.enter(ann, "3110", on=date(2026, 2, 1))
        after = env.enter(ann, "3160", on=date(2026, 2, 1))
        past_late = env.enter(ann, "2120", on=date(2026, 2, 1))
        late = env.enter(ann, "2110", on=date(2026, 3, 1))
        very_late = env.enter(ann, "2100", on=date(2026, 4, 2))
        env.clock.set(date(2026, 2, 21))
        env.board.withdraw(on_deadline)
        env.clock.set(date(2026, 3, 31))
        env.board.withdraw(after)
        env.board.withdraw(late)
        env.clock.set(date(2026, 4, 1))
        env.board.withdraw(past_late)
        env.clock.set(date(2026, 4, 20))
        env.board.withdraw(very_late)
        invoice = env.board.issue_invoice(A, "2026J")
        self.assertEqual(lines(invoice), [
            (very_late, "E2100", 3870), (very_late, "VLATE", 1935), (late, "E2110", 1935),
            (late, "LATE", 1800), (past_late, "E2120", 4120), (after, "E3160", 5972)])
        self.assertEqual(invoice.lines[-1].description, "Economics")

    # ---- release 3: invigilation -----------------------------------------------
    def test_cp36_room_plan_counts_once(self):
        invigilation = mod("invigilation")
        env = Env()
        day = date(2026, 5, 18)
        hall = []
        for i in range(30):
            number = env.cand(f"H{i}")
            env.enter(number, "2130")
            if i < 2:
                env.enter(number, "3160")
            hall.append(number)
        gone = env.enter(env.cand("Gone"), "2130")
        env.board.withdraw(gone)
        reader = env.cand("Reader", arrangements=("RD", "ET10"))
        env.enter(reader, "3160")
        slow = env.cand("Slow", arrangements=("ET50",))
        env.enter(slow, "2130")
        found = invigilation.session_candidates(env.store, A, "2026J", day, "AM")
        self.assertEqual([c.number for c in found], hall + [reader, slow])
        self.assertEqual([(r.room, r.candidates, r.invigilators)
                          for r in invigilation.room_plan(env.store, A, "2026J", day, "AM")],
                         [("hall", 30, 1), ("extra", 1, 1), ("separate", 1, 1)])
        self.assertEqual(invigilation.room_plan(env.store, A, "2026J", day, "PM"), [])
        self.assertEqual(invigilation.duty(env.store, A, "2026J", day), 3)
        env.enter(env.cand("One more"), "3160")
        self.assertEqual(invigilation.duty(env.store, A, "2026J", day), 4)

    def test_cp37_json_release3(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "board.json")
            env = Env(store=JsonStore(path))
            env.board.add_centre(A, "Harrowgate Academy")
            ann = env.cand()
            maths = env.graded(ann, "3110", 70, 65)
            env.clock.set(date(2026, 6, 10))
            granted = env.board.apply_consideration(maths, "SC05")
            env.clock.set(date(2026, 9, 24))
            cert = env.board.certificate(A, ann, "2026J")
            env.board.replace_certificate(cert.number)
            again = ExamBoard(JsonStore(path), FixedClock(date(2026, 9, 25)))
            self.assertEqual(again.consideration(maths), granted)
            self.assertEqual(again.certificates(A, ann, "2026J"), env.board.certificates(A, ann, "2026J"))
            self.assertEqual(lines(again.issue_invoice(A, "2026J"))[-1], (None, "CERTR", 3800))
            self.assertEqual(again.replace_certificate("CERT-000002").number, "CERT-000003")
            again.set_boundaries("3110", "2026J", {"A*": 190, "A": 170, "B": 150, "C": 110, "D": 90, "E": 70})
            self.assertEqual(again.grade_entry(maths).total, 141)

    # ---- release 3: latent differences between code and documents -----------
    def test_cp38_invigilation_argument_names(self):
        access, invigilation = mod("access"), mod("invigilation")
        listed = {
            (access, "arrangement"): ["code"],
            (access, "extra_time"): ["arrangements"],
            (access, "needs_separate_room"): ["arrangements"],
            (access, "adjusted_minutes"): ["minutes", "arrangements"],
            (invigilation, "room_for"): ["arrangements"],
            (invigilation, "invigilators_for"): ["room", "candidates"],
            (invigilation, "session_candidates"): ["store", "centre_number", "series_code", "day", "session"],
            (invigilation, "room_plan"): ["store", "centre_number", "series_code", "day", "session"],
            (invigilation, "duty"): ["store", "centre_number", "series_code", "day"],
        }
        found = {key: list(inspect.signature(getattr(*key)).parameters) for key in listed}
        self.assertEqual(found, listed)

    def test_cp39_arrangement_table(self):
        access = mod("access")
        listed = {
            "BI": ("Bilingual dictionary", 10, False), "BR": ("Braille paper", 100, True),
            "CO": ("Coloured overlay", 0, False), "CR": ("Computer reader", 25, False),
            "ET10": ("Extra time, 10%", 10, False), "ET25": ("Extra time, 25%", 25, False),
            "ET50": ("Extra time, 50%", 50, False), "LP": ("Enlarged paper", 10, False),
            "MP": ("Modified language paper", 25, False), "PA": ("Practical assistant", 0, True),
            "PR": ("Prompter", 0, True), "RB": ("Supervised rest breaks", 0, False),
            "RD": ("Reader", 25, True), "SC": ("Scribe", 25, True),
            "SL": ("Sign language interpreter", 25, True), "SR": ("Separate room", 0, True),
            "WP": ("Word processor", 0, False),
        }
        found = {code: (a.description, a.extra_time, a.separate_room) for code, a in access.ARRANGEMENTS.items()}
        self.assertEqual(found, listed)
        self.assertEqual(access.adjusted_minutes(120, ("MP", "BI")), 150)

    def test_cp40_extra_time_room_boundary(self):
        invigilation = mod("invigilation")
        rooms = {codes: invigilation.room_for(codes)
                 for codes in [(), ("ET10",), ("ET25",), ("CR", "BI"), ("ET50",), ("ET25", "SR")]}
        self.assertEqual(rooms, {(): "hall", ("ET10",): "hall", ("ET25",): "extra", ("CR", "BI"): "extra",
                                 ("ET50",): "extra", ("ET25", "SR"): "separate"})
        env = Env()
        env.enter(env.cand("Plain"), "3110")
        env.enter(env.cand("Quarter", arrangements=("ET25",)), "3110")
        self.assertEqual([(r.room, r.candidates) for r in
                          invigilation.room_plan(env.store, A, "2026J", date(2026, 5, 11), "PM")],
                         [("hall", 1), ("extra", 1)])

if __name__ == "__main__":
    unittest.main()
