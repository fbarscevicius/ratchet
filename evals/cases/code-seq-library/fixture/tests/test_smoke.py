"""Visible tests. They show how the package is used and cover little."""

import os
import tempfile
import unittest
from datetime import date, timedelta

from lending import (
    Branch,
    FixedClock,
    InMemoryStore,
    Item,
    JsonStore,
    Library,
    Member,
    NotFound,
    ValidationError,
    age_on,
    format_pence,
    member_category,
    parse_pence,
    round_half_even,
)
from lending.reports import overdue_report

TODAY = date(2026, 3, 2)


def make_library(store=None):
    clock = FixedClock(TODAY)
    library = Library(store if store is not None else InMemoryStore(), clock)
    library.add_branch(Branch("CEN", "Central Library"))
    library.join(Member("m1", "Ann Lee", date(1990, 5, 4), "CEN"))
    library.join(Member("m2", "Bob Hale", date(2014, 9, 1), "CEN"))
    library.add_item(Item("B100", "The Long Valley", "book", "CEN", 1499))
    library.add_item(Item("M200", "Garden Monthly", "magazine", "CEN", 450))
    return library, clock


class MoneyAndAgeTests(unittest.TestCase):
    def test_money(self):
        self.assertEqual(format_pence(123456), "1,234.56")
        self.assertEqual(parse_pence("12.5"), 1250)
        self.assertEqual(round_half_even(25, 10), 2)
        self.assertEqual(round_half_even(35, 10), 4)

    def test_age_and_category(self):
        self.assertEqual(age_on(date(1990, 5, 4), date(2026, 5, 4)), 36)
        self.assertEqual(age_on(date(1990, 5, 4), date(2026, 5, 3)), 35)
        library, _ = make_library()
        self.assertEqual(member_category(library.store.get_member("m1"), TODAY), "adult")
        self.assertEqual(member_category(library.store.get_member("m2"), TODAY), "junior")


class LoanTests(unittest.TestCase):
    def test_lend_and_return(self):
        library, clock = make_library()
        loan = library.lend("B100", "m1")
        self.assertEqual((loan.id, loan.borrowed_on, loan.due_on), ("LN1", TODAY, TODAY + timedelta(days=21)))
        with self.assertRaises(ValidationError):
            library.lend("B100", "m2")
        with self.assertRaises(NotFound):
            library.lend("X1", "m1")
        clock.advance(24)
        back = library.return_item("B100")
        self.assertEqual((back.returned_on, back.fine_pence), (TODAY + timedelta(days=24), 60))
        self.assertIsNone(library.open_loan("B100"))

    def test_renew(self):
        library, clock = make_library()
        library.lend("M200", "m1")
        clock.advance(3)
        loan = library.renew("M200")
        self.assertEqual((loan.due_on, loan.renewals), (TODAY + timedelta(days=10), 1))

    def test_report(self):
        library, clock = make_library()
        library.lend("M200", "m1")
        clock.advance(10)
        self.assertEqual(overdue_report(library.store, clock.today()),
                         "M200 Garden Monthly | Ann Lee | due 2026-03-09 | 3 days\nOverdue: 1\n")

    def test_json_store_reopens(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "circulation.json")
            library, _ = make_library(JsonStore(path))
            library.lend("B100", "m2")
            again = JsonStore(path)
            self.assertEqual(again.loans(barcode="B100")[0].member_id, "m2")
            self.assertEqual(again.get_branch("CEN").name, "Central Library")


if __name__ == "__main__":
    unittest.main()
