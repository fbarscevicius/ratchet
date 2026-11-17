"""Visible tests. They show how the package is used; they cover little."""

import io
import os
import tempfile
import unittest
from datetime import date, datetime, timezone

from bookings import (
    BookingService,
    CapacityExceeded,
    Customer,
    FixedClock,
    InMemoryStore,
    JsonStore,
    Room,
    SlotUnavailable,
    Venue,
    format_money,
    parse_money,
)
from bookings.cli import main
from bookings.money import div_half_up
from bookings.reporting import agenda, busiest_room, occupancy_percent, weekly_bookings
from bookings.timeutil import hours_text, local_date, month_bounds, parse_iso, week_start

UTC = timezone.utc
VENUE = Venue(
    "Test Venue",
    0,
    (
        Room("hall", "Hall", 50, 10000, "hall"),
        Room("board", "Board", 10, 4000, "meeting"),
    ),
)
NOW = datetime(2026, 6, 1, 9, 0, tzinfo=UTC)


def make_service(store=None):
    store = store or InMemoryStore()
    store.add_customer(Customer("c1", "Ann Archer", "standard"))
    return BookingService(VENUE, store, FixedClock(NOW))


def at(day, hour, minute=0):
    return datetime(2026, 6, day, hour, minute, tzinfo=UTC)


class MoneyTests(unittest.TestCase):
    def test_format_small_amounts(self):
        self.assertEqual(format_money(1230), "12.30")
        self.assertEqual(format_money(5), "0.05")

    def test_parse(self):
        self.assertEqual(parse_money("12.30"), 1230)
        self.assertEqual(parse_money("7"), 700)

    def test_half_up(self):
        self.assertEqual(div_half_up(5, 2), 3)
        self.assertEqual(div_half_up(-5, 2), -3)


class BookingTests(unittest.TestCase):
    def test_book_and_invoice(self):
        service = make_service()
        booking = service.book("hall", "c1", at(10, 10), at(10, 12), 20)
        self.assertEqual(booking.status, "confirmed")
        invoice = service.invoice_for(booking.id)
        self.assertEqual(invoice.lines[0].description, "Room hire")
        self.assertEqual(invoice.lines[0].amount_minor, 20000)
        self.assertEqual(invoice.total_minor, invoice.net_minor + invoice.vat_minor)

    def test_overlap_rejected(self):
        service = make_service()
        service.book("hall", "c1", at(10, 10), at(10, 12), 20)
        with self.assertRaises(SlotUnavailable):
            service.book("hall", "c1", at(10, 11), at(10, 13), 20)

    def test_capacity(self):
        service = make_service()
        with self.assertRaises(CapacityExceeded):
            service.book("board", "c1", at(10, 10), at(10, 12), 11)

    def test_cancel_far_ahead_refunds(self):
        service = make_service()
        booking = service.book("hall", "c1", at(20, 10), at(20, 12), 20)
        cancelled = service.cancel(booking.id)
        self.assertEqual(cancelled.status, "cancelled")
        self.assertEqual(cancelled.refund_minor, booking.total_minor)

    def test_quote_weekday(self):
        service = make_service()
        quote = service.quote("hall", at(10, 10), at(10, 12))
        self.assertEqual(quote.net_minor, 20000)


class StoreAndReportTests(unittest.TestCase):
    def test_json_store_keeps_customers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "store.json")
            make_service(JsonStore(path))
            self.assertEqual(JsonStore(path).get_customer("c1").name, "Ann Archer")

    def test_agenda_lines(self):
        service = make_service()
        service.book("hall", "c1", at(10, 14), at(10, 16), 20)
        service.book("hall", "c1", at(10, 9), at(10, 11), 20)
        lines = agenda(service.store.all_bookings(), date(2026, 6, 10), 0)
        self.assertEqual(lines, ["09:00-11:00 hall B-0002", "14:00-16:00 hall B-0001"])


class ReportTests(unittest.TestCase):
    def test_weekly_and_busiest(self):
        service = make_service()
        service.book("hall", "c1", at(10, 9), at(10, 11), 20)
        service.book("hall", "c1", at(11, 9), at(11, 10), 20)
        service.book("board", "c1", at(11, 9), at(11, 10), 5)
        week = weekly_bookings(service.store.all_bookings(), date(2026, 6, 12), 0)
        self.assertEqual(list(week), [date(2026, 6, 10), date(2026, 6, 11)])
        self.assertEqual(busiest_room(service.store.all_bookings(), 0), "hall")
        self.assertIsNone(busiest_room([], 0))

    def test_occupancy(self):
        service = make_service()
        service.book("hall", "c1", at(10, 8), at(10, 15), 20)
        self.assertEqual(occupancy_percent(service.store.all_bookings(), "hall", date(2026, 6, 10), 0), 50)


class TimeTests(unittest.TestCase):
    def test_week_and_month(self):
        self.assertEqual(week_start(date(2026, 6, 14)), date(2026, 6, 8))
        self.assertEqual(month_bounds(2026, 12), (date(2026, 12, 1), date(2026, 12, 31)))
        self.assertEqual(month_bounds(2026, 2)[1], date(2026, 2, 28))

    def test_hours_text(self):
        self.assertEqual(hours_text(90), "1:30")
        self.assertEqual(hours_text(-5), "-0:05")

    def test_parse_with_offset_and_z(self):
        self.assertEqual(parse_iso("2026-06-10T10:00+02:00"), at(10, 8))
        self.assertEqual(parse_iso("2026-06-10T08:00Z"), at(10, 8))

    def test_local_date_uses_offset(self):
        self.assertEqual(local_date(at(10, 23, 30), 60), date(2026, 6, 11))


class CliTests(unittest.TestCase):
    def test_rooms_command(self):
        out = io.StringIO()
        self.assertEqual(main(["rooms"], out=out), 0)
        self.assertIn("hall\tGreat Hall\t100\t120.00", out.getvalue())

    def test_unknown_room_reports_error(self):
        out, err = io.StringIO(), io.StringIO()
        code = main(["quote", "--room", "nope", "--start", "2026-06-10T10:00",
                     "--end", "2026-06-10T12:00"], out=out, err=err)
        self.assertEqual(code, 2)
        self.assertTrue(err.getvalue().startswith("error:"))


if __name__ == "__main__":
    unittest.main()
