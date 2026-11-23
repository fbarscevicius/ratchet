"""Hidden checkpoint tests. Test names start with test_cpNN, NN is the checkpoint number."""

import dataclasses
import importlib
import os
import tempfile
import unittest
from datetime import date, timedelta

import lending.errors as E
from lending.clock import FixedClock
from lending.models import Branch, Item, Member
from lending.service import Library
from lending.storage import InMemoryStore, JsonStore

TODAY = date(2026, 3, 2)


def mod(name):
    """Import a module of a release inside the test, so a missing one fails only its own tests."""
    return importlib.import_module("lending." + name)


def d(n):
    return TODAY + timedelta(days=n)


def born(age):
    """A date of birth giving this age on every day of the tests, well away from the birthday."""
    return date(TODAY.year - age, 1, 10)


class Env:
    def __init__(self, store=None):
        self.store = store if store is not None else InMemoryStore()
        self.clock = FixedClock(TODAY)
        self.lib = Library(self.store, self.clock)
        for code, name in (("CEN", "Central Library"), ("NTH", "Northgate"), ("MILL", "Millbrook")):
            self.lib.add_branch(Branch(code, name))

    def member(self, mid, age=40, home="CEN"):
        try:
            self.store.get_member(mid)
        except E.NotFound:
            self.lib.join(Member(mid, mid.title(), born(age), home))

    def item(self, barcode, kind="book", branch="CEN", price=1500):
        try:
            self.store.get_item(barcode)
        except E.NotFound:
            self.lib.add_item(Item(barcode, "Title " + barcode, kind, branch, price))

    def day(self, n):
        self.clock.set(d(n))

    def lend(self, barcode, mid, kind="book", branch="CEN", price=1500, age=40, home="CEN"):
        self.item(barcode, kind, branch, price)
        self.member(mid, age, home)
        return self.lib.lend(barcode, mid)


def fields(obj, *names):
    return tuple(getattr(obj, n) for n in names)


def ids(holds):
    return [h.id for h in holds]


HOLD = ("id", "barcode", "member_id", "placed_on", "status", "ready_on", "expires_on")
LINE = ("id", "member_id", "day", "kind", "amount_pence", "barcode")


def lines(store, member_id, *names):
    return [fields(line, *names) for line in mod("accounts").statement(store, member_id)]


class Checkpoints(unittest.TestCase):
    # ---- release 1: holds --------------------------------------------------
    def test_cp01_hold_record(self):
        holds, accounts = mod("holds"), mod("accounts")
        self.assertEqual([f.name for f in dataclasses.fields(holds.Hold)][:7], list(HOLD))
        env = Env()
        env.lend("B1", "ann")
        env.lend("B2", "ann")
        env.member("bob")
        env.member("cy")
        env.day(1)
        h1 = holds.place_hold(env.lib, "bob", "B1")
        self.assertEqual(fields(h1, *HOLD), ("H1", "B1", "bob", d(1), "waiting", None, None))
        self.assertEqual(holds.place_hold(env.lib, "cy", "B2").id, "H2")
        self.assertEqual(holds.place_hold(env.lib, "cy", "B1").id, "H3")
        self.assertEqual(holds.get_hold(env.store, "H1").member_id, "bob")
        with self.assertRaises(E.NotFound):
            holds.get_hold(env.store, "H9")
        self.assertEqual(accounts.balance(env.store, "cy"), 0)
        self.assertEqual(accounts.statement(env.store, "bob"), [])

    def test_cp02_hold_refusals(self):
        holds = mod("holds")
        env = Env()
        env.lend("B1", "ann")
        env.item("B2")
        env.member("bob")
        env.member("cy")
        with self.assertRaises(E.ValidationError):
            holds.place_hold(env.lib, "bob", "B2")
        with self.assertRaises(E.ValidationError):
            holds.place_hold(env.lib, "ann", "B1")
        holds.place_hold(env.lib, "bob", "B1")
        with self.assertRaises(E.ValidationError):
            holds.place_hold(env.lib, "bob", "B1")
        with self.assertRaises(E.NotFound):
            holds.place_hold(env.lib, "zed", "B1")
        with self.assertRaises(E.NotFound):
            holds.place_hold(env.lib, "bob", "NOPE")
        env.day(2)
        env.lib.return_item("B1")
        self.assertEqual(holds.place_hold(env.lib, "cy", "B1").status, "waiting")
        with self.assertRaises(E.ValidationError):
            holds.place_hold(env.lib, "bob", "B1")

    def test_cp03_hold_limit(self):
        holds = mod("holds")
        env = Env()
        for n in range(1, 9):
            env.lend(f"I{n}", "own")
        env.member("ad", age=40)
        env.member("old", age=70)
        env.member("jr", age=12)
        for n in range(1, 7):
            holds.place_hold(env.lib, "ad", f"I{n}")
            holds.place_hold(env.lib, "old", f"I{n}")
        with self.assertRaises(E.ValidationError):
            holds.place_hold(env.lib, "ad", "I7")
        with self.assertRaises(E.ValidationError):
            holds.place_hold(env.lib, "old", "I7")
        made = [holds.place_hold(env.lib, "jr", f"I{n}") for n in range(1, 4)]
        with self.assertRaises(E.ValidationError):
            holds.place_hold(env.lib, "jr", "I4")
        holds.cancel_hold(env.lib, made[0].id)
        self.assertEqual(holds.place_hold(env.lib, "jr", "I4").status, "waiting")

    def test_cp04_queue_order(self):
        holds = mod("holds")
        env = Env()
        env.lend("B1", "own")
        env.item("B9")
        self.assertEqual(holds.queue(env.store, "B9"), [])
        with self.assertRaises(E.NotFound):
            holds.queue(env.store, "NOPE")
        env.day(1)
        for mid in ("m05", "m03"):
            env.member(mid)
            holds.place_hold(env.lib, mid, "B1")
        env.day(2)
        for mid in ("m01", "m02", "m04", "m06", "m07", "m08", "m09", "m10", "m11", "m12"):
            env.member(mid)
            holds.place_hold(env.lib, mid, "B1")
        holds.cancel_hold(env.lib, "H4")
        expected = ["H1", "H2", "H3", "H5", "H6", "H7", "H8", "H9", "H10", "H11", "H12"]
        self.assertEqual(ids(holds.queue(env.store, "B1")), expected)
        self.assertEqual([h.member_id for h in holds.queue(env.store, "B1")][:3], ["m05", "m03", "m01"])

    def test_cp05_ready_on_return(self):
        holds = mod("holds")
        env = Env()
        env.lend("B1", "ann")
        env.member("bob")
        env.member("cy")
        env.day(1)
        holds.place_hold(env.lib, "bob", "B1")
        env.day(2)
        holds.place_hold(env.lib, "cy", "B1")
        env.day(5)
        env.lib.return_item("B1")
        self.assertEqual(fields(holds.get_hold(env.store, "H1"), "status", "ready_on", "expires_on"),
                         ("ready", d(5), d(12)))
        self.assertEqual(ids(holds.queue(env.store, "B1")), ["H2"])
        with self.assertRaises(E.ValidationError):
            env.lib.lend("B1", "cy")
        env.day(6)
        loan = env.lib.lend("B1", "bob")
        self.assertEqual((loan.member_id, loan.borrowed_on), ("bob", d(6)))
        self.assertEqual(holds.get_hold(env.store, "H1").status, "collected")
        self.assertEqual(fields(holds.get_hold(env.store, "H2"), "status", "ready_on"), ("waiting", None))

    def test_cp06_hold_expiry(self):
        holds = mod("holds")
        env = Env()
        env.lend("B1", "ann")
        env.lend("B2", "ann")
        for mid in ("bob", "cy", "dee"):
            env.member(mid)
        env.day(1)
        holds.place_hold(env.lib, "bob", "B1")
        holds.place_hold(env.lib, "cy", "B1")
        holds.place_hold(env.lib, "dee", "B2")
        env.day(3)
        env.lib.return_item("B2")
        env.lib.return_item("B1")
        env.day(10)
        self.assertEqual(holds.expire_holds(env.lib), [])
        self.assertEqual(holds.get_hold(env.store, "H1").status, "ready")
        env.day(11)
        expired = holds.expire_holds(env.lib)
        self.assertEqual([(h.id, h.status) for h in expired], [("H1", "expired"), ("H3", "expired")])
        self.assertEqual(fields(holds.get_hold(env.store, "H2"), "status", "ready_on", "expires_on"),
                         ("ready", d(11), d(18)))
        with self.assertRaises(E.ValidationError):
            env.lib.lend("B1", "bob")
        env.lib.lend("B1", "cy")
        self.assertEqual(holds.get_hold(env.store, "H2").status, "collected")
        self.assertEqual(env.lib.lend("B2", "bob").member_id, "bob")

    def test_cp07_cancel_hold(self):
        holds = mod("holds")
        env = Env()
        env.lend("B1", "ann")
        for mid in ("bob", "cy", "dee"):
            env.member(mid)
            holds.place_hold(env.lib, mid, "B1")
        self.assertEqual(holds.cancel_hold(env.lib, "H2").status, "cancelled")
        self.assertEqual(ids(holds.queue(env.store, "B1")), ["H1", "H3"])
        env.day(3)
        env.lib.return_item("B1")
        env.day(4)
        holds.cancel_hold(env.lib, "H1")
        self.assertEqual(fields(holds.get_hold(env.store, "H3"), "status", "ready_on", "expires_on"),
                         ("ready", d(4), d(11)))
        with self.assertRaises(E.ValidationError):
            holds.cancel_hold(env.lib, "H1")
        env.lib.lend("B1", "dee")
        with self.assertRaises(E.ValidationError):
            holds.cancel_hold(env.lib, "H3")
        with self.assertRaises(E.NotFound):
            holds.cancel_hold(env.lib, "H99")

    def test_cp08_renew_with_hold(self):
        holds = mod("holds")
        env = Env()
        env.lend("B1", "ann")
        env.member("bob")
        env.day(5)
        self.assertEqual(env.lib.renew("B1").due_on, d(26))
        env.day(6)
        hold = holds.place_hold(env.lib, "bob", "B1")
        env.day(7)
        with self.assertRaises(E.ValidationError):
            env.lib.renew("B1")
        self.assertEqual(env.lib.open_loan("B1").due_on, d(26))
        holds.cancel_hold(env.lib, hold.id)
        self.assertEqual(env.lib.renew("B1").due_on, d(28))

    # ---- release 1: accounts -----------------------------------------------
    def test_cp09_fine_lines(self):
        accounts = mod("accounts")
        self.assertEqual([f.name for f in dataclasses.fields(accounts.AccountLine)], list(LINE))
        env = Env()
        env.lend("B1", "ann")
        env.lend("B2", "bob")
        env.lend("B3", "jr", age=10)
        env.lend("M4", "dee", kind="magazine")
        env.day(10)
        env.lib.return_item("M4")
        env.day(21)
        env.lib.return_item("B2")
        env.day(31)
        self.assertEqual(env.lib.return_item("B1").fine_pence, 200)
        env.lib.return_item("B3")
        self.assertEqual(lines(env.store, "ann", *LINE), [("A2", "ann", d(31), "fine", 200, "B1")])
        self.assertEqual(lines(env.store, "dee", *LINE), [("A1", "dee", d(10), "fine", 30, "M4")])
        self.assertEqual(accounts.statement(env.store, "bob"), [])
        self.assertEqual(accounts.statement(env.store, "jr"), [])
        self.assertEqual((accounts.balance(env.store, "ann"), accounts.balance(env.store, "bob")), (200, 0))
        with self.assertRaises(E.NotFound):
            accounts.statement(env.store, "zed")
        with self.assertRaises(E.NotFound):
            accounts.balance(env.store, "zed")

    def test_cp10_payments(self):
        accounts = mod("accounts")
        env = Env()
        env.lend("B1", "ann")
        env.day(31)
        env.lib.return_item("B1")
        for bad in (0, -5, 201, 1.5, "100"):
            with self.assertRaises(E.ValidationError):
                accounts.pay(env.lib, "ann", bad)
        env.day(32)
        line = accounts.pay(env.lib, "ann", 150)
        self.assertEqual(fields(line, *LINE), ("A2", "ann", d(32), "payment", -150, None))
        self.assertEqual(accounts.balance(env.store, "ann"), 50)
        accounts.pay(env.lib, "ann", 50)
        self.assertEqual(accounts.balance(env.store, "ann"), 0)
        with self.assertRaises(E.ValidationError):
            accounts.pay(env.lib, "ann", 1)
        with self.assertRaises(E.NotFound):
            accounts.pay(env.lib, "zed", 1)
        self.assertEqual([k for (k,) in lines(env.store, "ann", "kind")], ["fine", "payment", "payment"])

    def test_cp11_borrow_block(self):
        accounts = mod("accounts")
        env = Env()
        env.lend("B1", "ann")
        env.lend("M1", "ann", kind="magazine")
        env.day(26)
        env.lib.return_item("M1")          # 19 days late, 1.90
        env.day(61)
        env.lib.return_item("B1")          # 40 days late, 8.00
        self.assertEqual(accounts.balance(env.store, "ann"), 990)
        env.lend("B2", "ann")
        env.lend("M2", "ann", kind="magazine")
        env.day(62)
        env.lib.renew("B2")
        env.day(69)
        env.lib.return_item("M2")          # 1 day late, 0.10
        self.assertEqual(accounts.balance(env.store, "ann"), 1000)
        with self.assertRaises(E.ValidationError):
            env.lend("B3", "ann")
        with self.assertRaises(E.ValidationError):
            env.lib.renew("B2")
        accounts.pay(env.lib, "ann", 10)
        self.assertEqual(env.lend("B3", "ann").member_id, "ann")
        self.assertEqual(env.lib.renew("B2").renewals, 2)

    def test_cp12_json_keeps_holds_and_lines(self):
        holds, accounts = mod("holds"), mod("accounts")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "circulation.json")
            env = Env(JsonStore(path))
            env.lend("B1", "ann")
            env.member("bob")
            env.member("cy")
            env.member("dee")
            env.day(1)
            holds.place_hold(env.lib, "bob", "B1")
            env.day(30)
            env.lib.return_item("B1")
            holds.place_hold(env.lib, "cy", "B1")
            again = JsonStore(path)
            self.assertEqual(fields(holds.get_hold(again, "H1"), *HOLD),
                             ("H1", "B1", "bob", d(1), "ready", d(30), d(37)))
            self.assertEqual(ids(holds.queue(again, "B1")), ["H2"])
            self.assertEqual(lines(again, "ann", *LINE), [("A1", "ann", d(30), "fine", 180, "B1")])
            lib = Library(again, FixedClock(d(31)))
            self.assertEqual(holds.place_hold(lib, "dee", "B1").id, "H3")
            self.assertEqual(accounts.pay(lib, "ann", 80).id, "A2")

    # ---- release 1: existing behaviour the documents fix -------------------
    def test_cp13_dvd_loan_period(self):
        loans = mod("loans")
        self.assertEqual(loans.due_date("dvd", TODAY), d(7))
        self.assertEqual(loans.due_date("magazine", TODAY), d(7))
        self.assertEqual(loans.due_date("book", TODAY), d(21))
        env = Env()
        self.assertEqual(env.lend("D1", "ann", kind="dvd").due_on, d(7))
        env.day(3)
        self.assertEqual(env.lib.renew("D1").due_on, d(10))

    def test_cp14_max_renewals(self):
        env = Env()
        env.lend("B1", "ann")
        for n in (1, 2):
            env.day(n)
            self.assertEqual(env.lib.renew("B1").renewals, n)
        env.day(3)
        with self.assertRaises(E.ValidationError):
            env.lib.renew("B1")
        self.assertEqual(fields(env.lib.open_loan("B1"), "renewals", "due_on"), (2, d(23)))

    def test_cp15_senior_half_before_cap(self):
        fines = mod("fines")
        dvd = Item("D1", "Film", "dvd", "CEN", 1000)
        book = Item("B1", "Book", "book", "CEN", 1000)
        senior = Member("old", "Old", born(70), "CEN")
        adult = Member("ad", "Ad", born(40), "CEN")
        self.assertEqual(fines.overdue_fine(dvd, senior, TODAY, d(15)), 750)
        self.assertEqual(fines.overdue_fine(dvd, senior, TODAY, d(12)), 600)
        self.assertEqual(fines.overdue_fine(dvd, senior, TODAY, d(20)), 800)
        self.assertEqual(fines.overdue_fine(dvd, adult, TODAY, d(15)), 800)
        self.assertEqual(fines.overdue_fine(book, senior, TODAY, d(3)), 30)

    def test_cp16_senior_from_65(self):
        members = mod("members")
        self.assertEqual(members.member_category(Member("a", "A", date(1961, 3, 2), "CEN"), TODAY), "senior")
        self.assertEqual(members.member_category(Member("b", "B", date(1961, 3, 3), "CEN"), TODAY), "adult")
        self.assertEqual(members.member_category(Member("c", "C", born(66), "CEN"), TODAY), "senior")
        self.assertEqual(members.member_category(Member("e", "E", born(16), "CEN"), TODAY), "adult")
        self.assertEqual(members.member_category(Member("f", "F", born(15), "CEN"), TODAY), "junior")
        env = Env()
        env.lend("B1", "sixty5", age=65)
        env.day(31)
        self.assertEqual(env.lib.return_item("B1").fine_pence, 100)

    # ---- release 2: pickup branches ----------------------------------------
    def test_cp17_pickup_branch(self):
        holds = mod("holds")
        self.assertEqual([f.name for f in dataclasses.fields(holds.Hold)], list(HOLD) + ["pickup_branch"])
        self.assertIsNone(dataclasses.fields(holds.Hold)[-1].default)
        env = Env()
        env.lend("B1", "ann")
        env.member("bob", home="NTH")
        env.member("cy")
        env.member("dee", home="MILL")
        env.member("eve")
        self.assertEqual(holds.place_hold(env.lib, "bob", "B1").pickup_branch, "NTH")
        self.assertEqual(holds.place_hold(env.lib, "cy", "B1", pickup_branch="MILL").pickup_branch, "MILL")
        self.assertEqual(holds.place_hold(env.lib, "dee", "B1", "CEN").pickup_branch, "CEN")
        with self.assertRaises(E.NotFound):
            holds.place_hold(env.lib, "eve", "B1", pickup_branch="XYZ")
        self.assertEqual(holds.get_hold(env.store, "H1").pickup_branch, "NTH")

    def test_cp18_transit_on_return(self):
        holds = mod("holds")
        env = Env()
        env.lend("B1", "ann")
        env.member("bob", home="NTH")
        env.member("cy")
        holds.place_hold(env.lib, "bob", "B1")
        holds.place_hold(env.lib, "cy", "B1")
        env.day(5)
        env.lib.return_item("B1")
        self.assertEqual(fields(holds.get_hold(env.store, "H1"), "status", "ready_on", "expires_on"),
                         ("in_transit", None, None))
        self.assertEqual(ids(holds.queue(env.store, "B1")), ["H2"])
        for mid in ("bob", "cy"):
            with self.assertRaises(E.ValidationError):
                env.lib.lend("B1", mid)
        with self.assertRaises(E.ValidationError):
            holds.receive_item(env.lib, "B1", "CEN")
        with self.assertRaises(E.NotFound):
            holds.receive_item(env.lib, "B1", "XYZ")
        env.day(7)
        hold = holds.receive_item(env.lib, "B1", "NTH")
        self.assertEqual(fields(hold, "id", "status", "ready_on", "expires_on"), ("H1", "ready", d(7), d(14)))
        with self.assertRaises(E.ValidationError):
            holds.receive_item(env.lib, "B1", "NTH")
        env.lib.lend("B1", "bob")
        self.assertEqual(holds.get_hold(env.store, "H1").status, "collected")
        env.lend("B2", "ann")
        env.member("dee", home="MILL")
        holds.place_hold(env.lib, "dee", "B2")
        env.lend("B3", "ann")
        with self.assertRaises(E.NotFound):
            env.lib.return_item("B3", at_branch="XYZ")
        env.day(8)
        env.lib.return_item("B2", at_branch="MILL")
        self.assertEqual(fields(holds.get_hold(env.store, "H3"), "status", "ready_on", "expires_on"),
                         ("ready", d(8), d(15)))

    def test_cp19_transit_after_expiry_and_cancel(self):
        holds = mod("holds")
        env = Env()
        env.lend("B1", "ann")
        env.member("bob")
        env.member("cy", home="NTH")
        env.member("dee")
        for mid in ("bob", "cy", "dee"):
            holds.place_hold(env.lib, mid, "B1")
        env.day(3)
        env.lib.return_item("B1")
        env.day(11)
        self.assertEqual(ids(holds.expire_holds(env.lib)), ["H1"])
        self.assertEqual(fields(holds.get_hold(env.store, "H2"), "status", "ready_on"), ("in_transit", None))
        env.day(12)
        holds.receive_item(env.lib, "B1", "NTH")
        env.day(13)
        holds.cancel_hold(env.lib, "H2")
        self.assertEqual(fields(holds.get_hold(env.store, "H3"), "status", "ready_on"), ("in_transit", None))
        env.lend("B2", "ann")
        env.member("eve", home="NTH")
        env.member("fay", home="NTH")
        holds.place_hold(env.lib, "eve", "B2")
        holds.place_hold(env.lib, "fay", "B2")
        env.lib.return_item("B2", at_branch="NTH")
        env.day(14)
        holds.cancel_hold(env.lib, "H4")
        self.assertEqual(fields(holds.get_hold(env.store, "H5"), "status", "ready_on", "expires_on"),
                         ("ready", d(14), d(21)))

    def test_cp20_in_transit_is_active(self):
        holds = mod("holds")
        env = Env()
        for n in range(1, 5):
            env.lend(f"B{n}", "own")
        env.member("jr", age=12, home="NTH")
        env.member("cy")
        holds.place_hold(env.lib, "jr", "B1")
        env.day(2)
        env.lib.return_item("B1")
        self.assertEqual(holds.get_hold(env.store, "H1").status, "in_transit")
        with self.assertRaises(E.ValidationError):
            holds.cancel_hold(env.lib, "H1")
        with self.assertRaises(E.ValidationError):
            holds.place_hold(env.lib, "jr", "B1")
        self.assertEqual(holds.place_hold(env.lib, "cy", "B1").status, "waiting")
        holds.place_hold(env.lib, "jr", "B2")
        holds.place_hold(env.lib, "jr", "B3")
        with self.assertRaises(E.ValidationError):
            holds.place_hold(env.lib, "jr", "B4")

    # ---- release 2: lost items ---------------------------------------------
    def test_cp21_lost_lines_in_order(self):
        lost = mod("lost")
        loan_fields = [f.name for f in dataclasses.fields(mod("models").Loan)]
        self.assertEqual(loan_fields, ["id", "barcode", "member_id", "borrowed_on", "due_on", "returned_on",
                                       "renewals", "fine_pence", "lost_on"])
        env = Env()
        env.lend("B1", "ann", price=1500)
        env.lend("B2", "jr", age=12, price=800)
        env.lend("B3", "bob", price=1200)
        env.day(1)
        loan = lost.declare_lost(env.lib, "B2")
        self.assertEqual(fields(loan, "lost_on", "returned_on", "fine_pence"), (d(1), None, 0))
        self.assertEqual(lines(env.store, "jr", "kind", "amount_pence", "barcode"),
                         [("lost", 800, "B2"), ("processing", 500, "B2")])
        env.day(20)
        lost.declare_lost(env.lib, "B3")
        self.assertEqual([k for (k,) in lines(env.store, "bob", "kind")], ["lost", "processing"])
        env.day(31)
        loan = lost.declare_lost(env.lib, "B1")
        self.assertEqual(fields(loan, "lost_on", "returned_on", "fine_pence"), (d(31), None, 200))
        self.assertEqual(lines(env.store, "ann", *LINE),
                         [("A5", "ann", d(31), "fine", 200, "B1"), ("A6", "ann", d(31), "lost", 1500, "B1"),
                          ("A7", "ann", d(31), "processing", 500, "B1")])
        self.assertIsNone(env.lib.open_loan("B1"))
        self.assertEqual(env.lib.open_loans("ann"), [])
        env.member("cy")
        with self.assertRaises(E.ValidationError):
            env.lib.lend("B1", "cy")
        with self.assertRaises(E.ValidationError):
            lost.declare_lost(env.lib, "B1")
        with self.assertRaises(E.NotFound):
            lost.declare_lost(env.lib, "NOPE")

    def test_cp22_found_refund_boundary(self):
        lost = mod("lost")
        env = Env()
        env.lend("B1", "ann", price=1500)
        env.lend("B2", "bob", price=1200)
        env.day(10)
        lost.declare_lost(env.lib, "B1")
        lost.declare_lost(env.lib, "B2")
        env.day(70)
        loan = env.lib.return_item("B1")
        self.assertEqual(fields(loan, "returned_on", "lost_on", "fine_pence"), (d(70), d(10), 0))
        self.assertEqual(lines(env.store, "ann", "day", "kind", "amount_pence"),
                         [(d(10), "lost", 1500), (d(10), "processing", 500), (d(70), "refund", -1500)])
        self.assertEqual(mod("accounts").balance(env.store, "ann"), 500)
        env.day(71)
        loan = env.lib.return_item("B2")
        self.assertEqual(fields(loan, "returned_on", "lost_on"), (d(71), d(10)))
        self.assertEqual([k for (k,) in lines(env.store, "bob", "kind")], ["lost", "processing"])
        self.assertEqual(env.lend("B2", "cy").member_id, "cy")
        with self.assertRaises(E.ValidationError):
            env.lib.return_item("B1")

    def test_cp23_found_item_and_holds(self):
        holds, lost = mod("holds"), mod("lost")
        env = Env()
        env.lend("B1", "ann")
        env.member("bob")
        env.member("cy", home="NTH")
        env.member("dee")
        holds.place_hold(env.lib, "bob", "B1")
        holds.place_hold(env.lib, "cy", "B1")
        env.day(5)
        lost.declare_lost(env.lib, "B1")
        self.assertEqual(ids(holds.queue(env.store, "B1")), ["H1", "H2"])
        with self.assertRaises(E.ValidationError):
            env.lib.lend("B1", "dee")
        env.day(20)
        env.lib.return_item("B1", at_branch="NTH")
        self.assertEqual(holds.get_hold(env.store, "H1").status, "in_transit")
        env.day(21)
        self.assertEqual(fields(holds.receive_item(env.lib, "B1", "CEN"), "status", "expires_on"), ("ready", d(28)))
        self.assertEqual(env.lib.lend("B1", "bob").due_on, d(42))

    def test_cp24_lost_charges_block(self):
        accounts, lost = mod("accounts"), mod("lost")
        env = Env()
        env.lend("B1", "ann", price=1200)
        env.lend("B3", "ann")
        env.day(1)
        lost.declare_lost(env.lib, "B1")
        self.assertEqual(accounts.balance(env.store, "ann"), 1700)
        with self.assertRaises(E.ValidationError):
            env.lend("B2", "ann")
        with self.assertRaises(E.ValidationError):
            env.lib.renew("B3")
        accounts.pay(env.lib, "ann", 1700)
        self.assertEqual(env.lend("B2", "ann").member_id, "ann")
        self.assertEqual(env.lib.renew("B3").due_on, d(22))

    def test_cp25_json_keeps_transit_and_lost(self):
        holds = mod("holds")
        lost = mod("lost")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "circulation.json")
            env = Env(JsonStore(path))
            env.lend("B1", "ann")
            env.lend("B2", "ann")
            env.member("bob", home="NTH")
            holds.place_hold(env.lib, "bob", "B1")
            env.day(4)
            env.lib.return_item("B1")
            lost.declare_lost(env.lib, "B2")
            again = JsonStore(path)
            self.assertEqual(fields(holds.get_hold(again, "H1"), "status", "pickup_branch"), ("in_transit", "NTH"))
            self.assertEqual(fields(again.loans(barcode="B2")[0], "lost_on", "returned_on"), (d(4), None))
            self.assertEqual([k for (k,) in lines(again, "ann", "kind")], ["lost", "processing"])
            lib = Library(again, FixedClock(d(5)))
            self.assertEqual(fields(holds.receive_item(lib, "B1", "NTH"), "status", "expires_on"), ("ready", d(12)))
            self.assertIsNone(lib.open_loan("B2"))

    # ---- release 3: closures -----------------------------------------------
    def test_cp26_closure_days(self):
        closures = mod("closures")
        env = Env()
        self.assertIsNone(closures.add_closure(env.lib, "CEN", d(10)))
        closures.add_closure(env.lib, "CEN", d(3))
        closures.add_closure(env.lib, "CEN", d(10))
        closures.add_closure(env.lib, "NTH", d(4))
        self.assertEqual(closures.closures(env.store, "CEN"), [d(3), d(10)])
        self.assertEqual(closures.closures(env.store, "MILL"), [])
        for call in (lambda: closures.add_closure(env.lib, "XYZ", d(1)),
                     lambda: closures.closures(env.store, "XYZ"),
                     lambda: closures.next_open_day(env.store, "XYZ", d(1))):
            with self.assertRaises(E.NotFound):
                call()
        self.assertEqual(closures.next_open_day(env.store, "CEN", d(3)), d(4))
        self.assertEqual(closures.next_open_day(env.store, "CEN", d(2)), d(2))
        closures.add_closure(env.lib, "CEN", d(4))
        closures.add_closure(env.lib, "CEN", d(5))
        self.assertEqual(closures.next_open_day(env.store, "CEN", d(3)), d(6))
        sunday = date(2026, 3, 8)
        self.assertEqual(sunday.weekday(), 6)
        self.assertEqual(closures.next_open_day(env.store, "MILL", sunday), sunday)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "circulation.json")
            jenv = Env(JsonStore(path))
            closures.add_closure(jenv.lib, "NTH", d(9))
            closures.add_closure(jenv.lib, "NTH", d(8))
            self.assertEqual(closures.closures(JsonStore(path), "NTH"), [d(8), d(9)])

    def test_cp27_due_dates_move(self):
        closures = mod("closures")
        loans = mod("loans")
        env = Env()
        closures.add_closure(env.lib, "CEN", d(21))
        closures.add_closure(env.lib, "CEN", d(22))
        closures.add_closure(env.lib, "NTH", d(7))
        closures.add_closure(env.lib, "CEN", d(26))
        self.assertEqual(env.lend("B1", "ann").due_on, d(23))
        self.assertEqual(env.lend("B2", "ann", branch="NTH").due_on, d(21))
        self.assertEqual(env.lend("D1", "ann", kind="dvd", branch="NTH").due_on, d(8))
        self.assertEqual(loans.due_date("book", TODAY), d(21))
        env.day(5)
        self.assertEqual(env.lib.renew("B1").due_on, d(27))
        sunday = date(2026, 3, 8)
        env.clock.set(sunday)
        self.assertEqual(env.lend("D2", "ann", kind="dvd").due_on, sunday + timedelta(days=7))

    def test_cp28_pickup_deadline_moves(self):
        closures, holds = mod("closures"), mod("holds")
        env = Env()
        env.lend("B1", "ann")
        env.lend("B2", "ann")
        env.member("bob")
        env.member("cy", home="NTH")
        holds.place_hold(env.lib, "bob", "B1")
        holds.place_hold(env.lib, "cy", "B2")
        closures.add_closure(env.lib, "CEN", d(12))
        closures.add_closure(env.lib, "CEN", d(13))
        closures.add_closure(env.lib, "NTH", d(14))
        env.day(5)
        env.lib.return_item("B1")
        env.lib.return_item("B2")
        self.assertEqual(fields(holds.get_hold(env.store, "H1"), "status", "ready_on", "expires_on"),
                         ("ready", d(5), d(14)))
        env.day(7)
        self.assertEqual(fields(holds.receive_item(env.lib, "B2", "NTH"), "ready_on", "expires_on"), (d(7), d(15)))

    # ---- release 3: automatic renewals -------------------------------------
    def test_cp29_autorenew_window(self):
        autorenew, closures = mod("autorenew"), mod("closures")
        env = Env()
        for n, day in enumerate((0, 1, 3, 4, 5)):
            env.day(day)
            env.lend(f"M{n}", "ann", kind="magazine")
        closures.add_closure(env.lib, "CEN", d(17))
        env.day(8)
        self.assertEqual(autorenew.renew_due_loans(env.lib), {"renewed": ["M1", "M2", "M3"], "refused": {}})
        due = {f"M{n}": fields(env.lib.open_loan(f"M{n}"), "due_on", "renewals") for n in range(5)}
        self.assertEqual(due, {"M0": (d(7), 0), "M1": (d(15), 1), "M2": (d(18), 1), "M3": (d(18), 1),
                               "M4": (d(12), 0)})

    def test_cp30_autorenew_reasons(self):
        autorenew, holds, lost = mod("autorenew"), mod("holds"), mod("lost")
        env = Env()
        for barcode in ("L1", "K1", "Q1", "R1"):
            env.lend(barcode, "ann", kind="magazine")
        env.lend("N1", "dee", kind="magazine")
        env.lend("P1", "dee", kind="magazine")
        env.lend("Z1", "dee", price=100)
        env.member("bob")
        env.member("eve")
        for day in (1, 2):
            env.day(day)
            for barcode in ("L1", "Q1", "P1"):
                env.lib.renew(barcode)
        lost.declare_lost(env.lib, "Z1")
        for mid, barcode in (("bob", "K1"), ("bob", "Q1"), ("eve", "P1")):
            holds.place_hold(env.lib, mid, barcode)
        env.day(7)
        result = autorenew.renew_due_loans(env.lib)
        self.assertEqual(result, {"renewed": ["R1"],
                                  "refused": {"K1": "hold", "L1": "limit", "N1": "blocked", "P1": "blocked",
                                              "Q1": "hold"}})
        self.assertEqual(fields(env.lib.open_loan("R1"), "due_on", "renewals"), (d(14), 1))
        self.assertEqual(fields(env.lib.open_loan("L1"), "due_on", "renewals"), (d(9), 2))
        self.assertEqual(fields(env.lib.open_loan("N1"), "due_on", "renewals"), (d(7), 0))

    def test_cp31_autorenew_result(self):
        autorenew, lost = mod("autorenew"), mod("lost")
        env = Env()
        self.assertEqual(autorenew.renew_due_loans(env.lib), {"renewed": [], "refused": {}})
        for barcode in ("b2", "a5", "b10", "t1"):
            env.lend(barcode, "ann", kind="magazine")
        env.lend("s1", "gus", kind="magazine")
        env.day(1)
        lost.declare_lost(env.lib, "s1")
        env.lib.return_item("t1")
        env.day(6)
        self.assertEqual(autorenew.renew_due_loans(env.lib), {"renewed": ["a5", "b10", "b2"], "refused": {}})
        self.assertEqual(env.store.loans(barcode="s1")[0].due_on, d(7))
        self.assertEqual(env.store.loans(barcode="t1")[0].due_on, d(7))

    # ---- release 3: the changed borrowing block -----------------------------
    def test_cp32_block_from_five(self):
        accounts = mod("accounts")
        env = Env()
        env.lend("M1", "ann", kind="magazine")
        env.day(56)
        env.lib.return_item("M1")          # 49 days late, 4.90
        self.assertEqual(accounts.balance(env.store, "ann"), 490)
        env.lend("B2", "ann")
        env.lend("M2", "ann", kind="magazine")
        env.day(57)
        env.lib.renew("B2")
        env.day(64)
        env.lib.return_item("M2")          # 1 day late, 0.10
        self.assertEqual(accounts.balance(env.store, "ann"), 500)
        with self.assertRaises(E.ValidationError):
            env.lend("B3", "ann")
        with self.assertRaises(E.ValidationError):
            env.lib.renew("B2")
        accounts.pay(env.lib, "ann", 10)
        self.assertEqual(env.lend("B3", "ann").member_id, "ann")
        self.assertEqual(env.lib.renew("B2").renewals, 2)

    def test_cp33_block_stops_holds(self):
        accounts, holds = mod("accounts"), mod("holds")
        env = Env()
        env.lend("M1", "ann", kind="magazine")
        env.lend("B1", "bob")
        env.day(57)
        env.lib.return_item("M1")          # 50 days late, 5.00
        with self.assertRaises(E.ValidationError):
            holds.place_hold(env.lib, "ann", "B1")
        accounts.pay(env.lib, "ann", 1)
        self.assertEqual(holds.place_hold(env.lib, "ann", "B1").status, "waiting")


if __name__ == "__main__":
    unittest.main()
