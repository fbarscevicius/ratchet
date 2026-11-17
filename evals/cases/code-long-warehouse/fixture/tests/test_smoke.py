"""Visible tests. They show how the package is used and cover little."""

import io
import unittest
from datetime import date

from depot import (
    Catalog,
    Customer,
    FixedClock,
    InMemoryStore,
    NotFound,
    Product,
    ShortDated,
    ValidationError,
    Warehouse,
    format_cents,
    parse_cents,
)
from depot.cli import main
from depot.locations import parse_location
from depot.money import round_half_even

TODAY = date(2026, 9, 1)


def make_warehouse():
    catalog = Catalog([
        Product("BEANS", "Baked beans 2.6 kg", 420, "zero", inners_per_case=6),
        Product("MILK", "Whole milk 2 l", 189, "zero", perishable=True, inners_per_case=8),
    ])
    store = InMemoryStore()
    store.add_customer(Customer("C1", "Harbour Cafe"))
    return Warehouse(catalog, store, FixedClock(TODAY))


class MoneyTests(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_cents(123456), "1,234.56")
        self.assertEqual(format_cents(-5), "-0.05")

    def test_parse(self):
        self.assertEqual(parse_cents("12.3"), 1230)
        self.assertEqual(parse_cents("1,000"), 100000)

    def test_half_even(self):
        self.assertEqual(round_half_even(25, 10), 2)
        self.assertEqual(round_half_even(35, 10), 4)


class StockTests(unittest.TestCase):
    def test_receive_and_on_hand(self):
        wh = make_warehouse()
        wh.receive("b-001", "BEANS", 48, "PF-01-02")
        wh.receive("B-002", "BEANS", 12, "RS-04-10")
        self.assertEqual(wh.on_hand("BEANS"), 60)
        self.assertEqual(wh.store.get_lot("B-001").location, "PF-01-02")

    def test_receive_rules(self):
        wh = make_warehouse()
        with self.assertRaises(ShortDated):
            wh.receive("M-1", "MILK", 10, "PF-02-01", expires_on=date(2026, 9, 10))
        with self.assertRaises(ValidationError):
            wh.receive("B-9", "BEANS", 10, "PF-02-01", expires_on=date(2026, 12, 1))
        with self.assertRaises(NotFound):
            wh.on_hand("NOPE")

    def test_locations(self):
        self.assertEqual(parse_location("rs-07-31").code, "RS-07-31")
        with self.assertRaises(ValidationError):
            parse_location("XX-01-01")


class OrderTests(unittest.TestCase):
    def test_order_and_allocate(self):
        wh = make_warehouse()
        wh.receive("B-001", "BEANS", 48, "PF-01-02")
        order = wh.place_order("C1", [("BEANS", 10)], date(2026, 9, 3))
        self.assertEqual(order.status, "open")
        wh.allocate(order.id)
        self.assertEqual(wh.allocated("BEANS"), 10)
        picks = wh.pick_list(order.id)
        self.assertEqual([(p.location, p.lot_code, p.quantity) for p in picks], [("PF-01-02", "B-001", 10)])


class CliTests(unittest.TestCase):
    def test_price(self):
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(main(["price", "OIL-05"], out=out, err=err), 0)
        self.assertEqual(out.getvalue(), "OIL-05: 12.40 per each\n")


if __name__ == "__main__":
    unittest.main()
