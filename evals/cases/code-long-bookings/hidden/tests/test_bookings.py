"""Hidden checkpoint tests. Test names start with test_cpNN, NN is the checkpoint number."""

import io
import json
import os
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone

import bookings.cli as cli
import bookings.clock as clockmod
import bookings.config as config
import bookings.errors as E
import bookings.models as M
import bookings.money as money
import bookings.service as svcmod
import bookings.storage as storage
import bookings.timeutil as timeutil

UTC = timezone.utc
NOW = datetime(2026, 6, 1, 9, 0, tzinfo=UTC)


def at(offset, month, day, hour, minute=0, year=2026):
    """An aware datetime at a fixed offset (minutes) from UTC."""
    return datetime(year, month, day, hour, minute, tzinfo=timezone(timedelta(minutes=offset)))


def room(room_id="hall", rate=4000, kind="hall", capacity=50):
    return M.Room(room_id, room_id.title(), capacity, rate, kind)


class Env:
    def __init__(self, rooms=None, offset=0, now=NOW, store=None, customers=None):
        self.venue = M.Venue("V", offset, tuple(rooms or [room()]))
        self.store = store if store is not None else storage.InMemoryStore()
        self.clock = clockmod.FixedClock(now)
        self.svc = svcmod.BookingService(self.venue, self.store, self.clock)
        self.offset = offset
        for cid, tier in (customers or [("c1", "standard"), ("gold", "gold"),
                                        ("silver", "silver"), ("staff", "staff")]):
            self.store.add_customer(M.Customer(cid, cid.title(), tier))

    def t(self, month, day, hour, minute=0, year=2026):
        return at(self.offset, month, day, hour, minute, year)

    def book(self, month, day, h1, h2, room_id="hall", customer="c1", m1=0, m2=0, year=2026, **kw):
        return self.svc.book(room_id, customer, self.t(month, day, h1, m1, year),
                             self.t(month, day, h2, m2, year), kw.pop("attendees", 5), **kw)

    def quote(self, month, day, h1, h2, room_id="hall", m1=0, m2=0, **kw):
        return self.svc.quote(room_id, self.t(month, day, h1, m1), self.t(month, day, h2, m2), **kw)


class Checkpoints(unittest.TestCase):
    # ---- availability -------------------------------------------------
    def test_cp01_adjacent_meeting_room(self):
        env = Env([room("m", kind="meeting")])
        env.book(6, 10, 10, 11, "m")
        env.book(6, 10, 11, 12, "m")
        env.book(6, 10, 9, 10, "m")
        self.assertTrue(env.svc.is_available("m", env.t(6, 10, 12), env.t(6, 10, 13)))
        with self.assertRaises(E.SlotUnavailable):
            env.svc.book("m", "c1", env.t(6, 10, 10, 59), env.t(6, 10, 11, 59), 5)

    def test_cp02_buffer_hall_20(self):
        env = Env()
        env.book(6, 10, 12, 13)
        env.book(6, 10, 13, 14, m1=20, m2=20)
        env.book(6, 10, 10, 11, m1=40, m2=40)
        env2 = Env()
        env2.book(6, 10, 12, 13)
        with self.assertRaises(E.SlotUnavailable):
            env2.book(6, 10, 13, 14, m1=19, m2=19)
        with self.assertRaises(E.SlotUnavailable):
            env2.book(6, 10, 10, 11, m1=41, m2=41)
        self.assertFalse(env2.svc.is_available("hall", env2.t(6, 10, 13, 10), env2.t(6, 10, 14, 10)))

    def test_cp03_cancelled_frees_slot(self):
        env = Env()
        first = env.book(6, 10, 10, 12)
        env.svc.cancel(first.id)
        self.assertTrue(env.svc.is_available("hall", env.t(6, 10, 10), env.t(6, 10, 12)))
        second = env.book(6, 10, 10, 12)
        self.assertEqual(second.status, "confirmed")
        with self.assertRaises(E.CancellationError):
            env.svc.cancel(first.id)
        with self.assertRaises(E.NotFound):
            env.svc.cancel("B-9999")

    def test_cp04_opening_hours_local(self):
        env = Env(offset=120)
        env.book(6, 10, 8, 10)
        env.book(6, 10, 20, 22)
        for h1, m1, h2, m2 in [(7, 30, 9, 30), (20, 0, 22, 30), (21, 0, 23, 0), (7, 0, 8, 0)]:
            with self.assertRaises(E.OutsideOpeningHours):
                env.book(6, 10, h1, h2, m1=m1, m2=m2)
        with self.assertRaises(E.OutsideOpeningHours):
            env.svc.book("hall", "c1", env.t(6, 11, 20), env.t(6, 12, 1), 5)
        west = Env(offset=-300)
        west.book(6, 10, 21, 22)
        west.book(6, 10, 8, 9)
        with self.assertRaises(E.OutsideOpeningHours):
            west.book(6, 10, 7, 8, m1=30, m2=30)

    def test_cp05_capacity_limit(self):
        env = Env([room("small", capacity=10)])
        env.book(6, 10, 10, 11, "small", attendees=10)
        with self.assertRaises(E.CapacityExceeded):
            env.book(6, 11, 10, 11, "small", attendees=11)
        with self.assertRaises(E.ValidationError):
            env.book(6, 12, 10, 11, "small", attendees=0)

    def test_cp06_min_notice_24h(self):
        env = Env()
        env.svc.book("hall", "c1", datetime(2026, 6, 2, 9, 0, tzinfo=UTC),
                     datetime(2026, 6, 2, 10, 0, tzinfo=UTC), 5)
        for start in (datetime(2026, 6, 2, 8, 59, tzinfo=UTC), datetime(2026, 6, 1, 12, 0, tzinfo=UTC)):
            fresh = Env()
            with self.assertRaises(E.NoticeTooShort):
                fresh.svc.book("hall", "c1", start, start + timedelta(hours=2), 5)
        quote = Env().svc.quote("hall", datetime(2026, 6, 1, 12, 0, tzinfo=UTC),
                                datetime(2026, 6, 1, 13, 0, tzinfo=UTC))
        self.assertEqual(quote.net_minor, 4000)

    def test_cp07_min_notice_staff_exempt(self):
        env = Env()
        start = datetime(2026, 6, 1, 11, 0, tzinfo=UTC)
        booking = env.svc.book("hall", "staff", start, start + timedelta(hours=2), 5)
        self.assertEqual(booking.status, "confirmed")
        with self.assertRaises(E.NoticeTooShort):
            Env().svc.book("hall", "gold", start, start + timedelta(hours=2), 5)

    def test_cp08_free_slots(self):
        def grid(first, last):
            minute, stop, out = int(first[:2]) * 60 + int(first[3:]), int(last[:2]) * 60 + int(last[3:]), []
            while minute <= stop:
                out.append(f"{minute // 60:02d}:{minute % 60:02d}")
                minute += 30
            return out

        def local(strings, env):
            return [env.t(6, 10, int(s[:2]), int(s[3:])).astimezone(UTC) for s in strings]

        day = date(2026, 6, 10)
        env = Env(offset=120)
        empty = env.svc.find_free_slots("hall", day, 60)
        self.assertEqual(empty, local(grid("08:00", "21:00"), env))
        for slot in empty:
            self.assertEqual(slot.utcoffset(), timedelta(0))
        booking = env.book(6, 10, 10, 12)
        self.assertEqual(env.svc.find_free_slots("hall", day, 60),
                         local(grid("08:00", "08:30") + grid("12:30", "21:00"), env))
        self.assertEqual(env.svc.find_free_slots("hall", day, 90),
                         local(["08:00"] + grid("12:30", "20:30"), env))
        env.svc.cancel(booking.id)
        self.assertEqual(env.svc.find_free_slots("hall", day, 60), empty)
        self.assertEqual(env.svc.find_free_slots("hall", day, 840), local(["08:00"], env))
        self.assertEqual(env.svc.find_free_slots("hall", day, 841), [])
        for bad in (0, -30):
            with self.assertRaises(E.ValidationError):
                env.svc.find_free_slots("hall", day, bad)
        other = Env([room("a"), room("b")], offset=120)
        other.book(6, 10, 10, 12, "a")
        self.assertEqual(other.svc.find_free_slots("b", day, 60), empty)

    # ---- pricing --------------------------------------------------------
    def test_cp09_round_half_up(self):
        env = Env([room("r", rate=1003), room("q", rate=1001)])
        quote = env.quote(6, 10, 10, 11, "r", m2=30)
        self.assertEqual((quote.base_minor, quote.net_minor), (1505, 1505))
        quote = env.quote(6, 10, 10, 10, "q", m2=30)
        self.assertEqual(quote.base_minor, 501)

    def test_cp10_billed_blocks(self):
        env = Env([room("r", rate=6000)])
        expected = {30: 3000, 60: 6000, 61: 9000, 70: 9000, 90: 9000, 91: 12000}
        for minutes, price in expected.items():
            q = env.svc.quote("r", env.t(6, 10, 10), env.t(6, 10, 10) + timedelta(minutes=minutes))
            self.assertEqual(q.base_minor, price, minutes)
            self.assertEqual(q.billed_minutes, price // 100, minutes)

    def test_cp11_weekend_local_date(self):
        env = Env([room("r", rate=4002)], offset=-300)
        sunday = env.quote(6, 14, 20, 21, "r")
        self.assertEqual((sunday.surcharge_minor, sunday.room_minor), (1001, 5003))
        saturday = env.quote(6, 13, 8, 9, "r")
        self.assertEqual(saturday.surcharge_minor, 1001)
        friday = env.quote(6, 12, 20, 21, "r")
        self.assertEqual((friday.surcharge_minor, friday.room_minor), (0, 4002))
        monday = env.quote(6, 15, 8, 9, "r")
        self.assertEqual(monday.surcharge_minor, 0)

    def test_cp12_holiday_weekend(self):
        env = Env(offset=60)
        for month, day in [(1, 1), (4, 3), (4, 6), (5, 4), (5, 25), (8, 31), (12, 25), (12, 28)]:
            q = env.quote(month, day, 10, 11)
            self.assertEqual(q.surcharge_minor, 1000, (month, day))
        for month, day in [(5, 5), (5, 26), (12, 24)]:
            self.assertEqual(env.quote(month, day, 10, 11).surcharge_minor, 0, (month, day))

    def test_cp13_extras_priced(self):
        env = Env()
        extras = {"catering": 10, "projector": 1, "recording": 1}
        weekday = env.quote(6, 10, 10, 11, tier="gold", extras=extras)
        self.assertEqual(weekday.extras_minor, 19499)
        self.assertEqual(tuple(weekday.extra_lines), (("catering", 10, 12000), ("projector", 1, 2500),
                                                      ("recording", 1, 4999)))
        self.assertEqual((weekday.room_minor, weekday.discount_minor, weekday.net_minor),
                         (4000, 400, 23099))
        sunday = env.quote(6, 14, 10, 11, extras=extras)
        self.assertEqual((sunday.surcharge_minor, sunday.room_minor, sunday.extras_minor, sunday.net_minor),
                         (1000, 5000, 19499, 24499))
        with self.assertRaises(E.ValidationError):
            env.quote(6, 14, 10, 11, extras={"fireworks": 1})

    # ---- discounts ------------------------------------------------------
    def test_cp14_discount_tier(self):
        env = Env([room("r", rate=1010)])
        silver = env.quote(6, 10, 10, 11, "r", tier="silver")
        self.assertEqual((silver.discount_bp, silver.discount_minor, silver.net_minor), (500, 51, 959))
        gold = env.quote(6, 10, 10, 11, "r", tier="gold")
        self.assertEqual((gold.discount_bp, gold.discount_minor), (1000, 101))
        for tier in ("standard", "staff"):
            self.assertEqual(env.quote(6, 10, 10, 11, "r", tier=tier).discount_minor, 0)

    def test_cp15_promo_window(self):
        env = Env(offset=-300)
        for month, day, hour in [(4, 14, 10), (3, 1, 10), (5, 31, 20)]:
            q = env.quote(month, day, hour, hour + 1, promo_code="SPRING15")
            self.assertEqual(q.discount_bp, 1500, (month, day))
        q = env.quote(4, 14, 10, 11, promo_code=" spring15 ")
        self.assertEqual((q.discount_bp, q.discount_minor), (1500, 600))
        for month, day in [(2, 28), (6, 1)]:
            with self.assertRaises(E.InvalidPromoCode):
                env.quote(month, day, 10, 11, promo_code="SPRING15")
        with self.assertRaises(E.InvalidPromoCode):
            env.quote(4, 14, 10, 11, promo_code="NOSUCH")
        with self.assertRaises(E.InvalidPromoCode):
            env.book(6, 10, 10, 11, promo_code="NOSUCH")

    def test_cp16_stack_additive(self):
        env = Env()
        long6 = env.quote(6, 10, 8, 14, tier="silver")
        self.assertEqual((long6.base_minor, long6.discount_bp, long6.discount_minor), (24000, 1500, 3600))
        almost = env.svc.quote("hall", env.t(6, 10, 8), env.t(6, 10, 8) + timedelta(minutes=359),
                               tier="silver")
        self.assertEqual((almost.billed_minutes, almost.discount_bp), (360, 1500))
        short = env.svc.quote("hall", env.t(6, 10, 8), env.t(6, 10, 8) + timedelta(minutes=330),
                              tier="silver")
        self.assertEqual(short.discount_bp, 500)
        combo = env.quote(4, 14, 10, 11, tier="silver", promo_code="SPRING15")
        self.assertEqual((combo.discount_bp, combo.discount_minor), (2000, 800))
        self.assertEqual(env.quote(6, 10, 8, 14).discount_bp, 1000)

    def test_cp17_cap_20(self):
        env = Env()
        three = env.quote(4, 14, 8, 14, tier="gold", promo_code="SPRING15")
        self.assertEqual(three.discount_bp, 2000)
        self.assertEqual(three.discount_minor, 4800)
        two = env.quote(4, 14, 10, 11, tier="gold", promo_code="SPRING15")
        self.assertEqual((two.discount_bp, two.discount_minor, two.net_minor), (2000, 800, 3200))

    def test_cp18_no_loyalty(self):
        env = Env()
        for day in (8, 9, 10, 11, 12, 15, 16):
            booking = env.book(6, day, 10, 11)
            invoice = env.svc.invoice_for(booking.id)
            self.assertEqual([l.description for l in invoice.lines], ["Room hire"], day)
            self.assertEqual(invoice.net_minor, 4000, day)

    def test_cp19_discount_after_surcharge(self):
        env = Env()
        q = env.quote(6, 14, 10, 12, tier="gold")
        self.assertEqual((q.base_minor, q.surcharge_minor, q.room_minor), (8000, 2000, 10000))
        self.assertEqual((q.discount_minor, q.net_minor), (1000, 9000))

    # ---- cancellation ---------------------------------------------------
    def _cancel_at(self, env, booking, lead):
        env.clock.set(booking.start - lead)
        return env.svc.cancel(booking.id)

    def test_cp20_cancel_full_48(self):
        env = Env([room("r", rate=2001)])
        for day, lead in [(22, timedelta(hours=48)), (23, timedelta(hours=100)),
                          (24, timedelta(hours=48, minutes=1))]:
            booking = env.book(6, day, 10, 11, "r")
            done = self._cancel_at(env, booking, lead)
            self.assertEqual(done.status, "cancelled")
            self.assertEqual((done.fee_minor, done.refund_minor), (0, booking.total_minor), day)
            self.assertEqual(done.cancelled_at, env.clock.now())

    def test_cp21_cancel_half_rounding(self):
        env = Env([room("r", rate=2001)])
        booking = env.book(6, 22, 10, 11, "r")
        self.assertEqual(booking.total_minor, 2401)
        done = self._cancel_at(env, booking, timedelta(hours=47, minutes=59))
        self.assertEqual((done.fee_minor, done.refund_minor), (1201, 1200))
        booking = env.book(6, 23, 10, 11, "r")
        done = self._cancel_at(env, booking, timedelta(hours=24))
        self.assertEqual((done.fee_minor, done.refund_minor), (1201, 1200))
        booking = env.book(6, 24, 10, 11, "r")
        done = self._cancel_at(env, booking, timedelta(hours=23, minutes=59))
        self.assertEqual((done.fee_minor, done.refund_minor), (2401, 0))

    def test_cp22_cancel_meeting_exception(self):
        env = Env([room("m", rate=2001, kind="meeting")])
        for day, lead, fee in [(22, timedelta(hours=24), 0), (23, timedelta(hours=30), 0),
                               (24, timedelta(hours=23, minutes=59), 2401),
                               (25, timedelta(hours=5), 2401)]:
            booking = env.book(6, day, 10, 11, "m")
            done = self._cancel_at(env, booking, lead)
            self.assertEqual((done.fee_minor, done.refund_minor), (fee, 2401 - fee), day)

    # ---- invoicing ------------------------------------------------------
    def test_cp23_vat_single_rounding(self):
        env = Env([room("r", rate=1003)])
        booking = env.book(6, 10, 10, 11, "r", extras={"recording": 1})
        invoice = env.svc.invoice_for(booking.id)
        self.assertEqual((invoice.net_minor, invoice.vat_minor, invoice.total_minor), (6002, 1200, 7202))
        self.assertEqual(booking.total_minor, 7202)

    def test_cp24_catering_zero_rated(self):
        env = Env([room("r", rate=12000)])
        booking = env.book(6, 10, 10, 11, "r", extras={"catering": 10})
        invoice = env.svc.invoice_for(booking.id)
        self.assertEqual([(l.description, l.amount_minor, l.taxable) for l in invoice.lines],
                         [("Room hire", 12000, True), ("Extra: catering", 12000, False)])
        self.assertEqual((invoice.net_minor, invoice.vat_minor, invoice.total_minor), (24000, 2400, 26400))

    def test_cp25_invoice_number_local_year(self):
        env = Env(offset=120, now=datetime(2026, 12, 31, 23, 30, tzinfo=UTC))
        numbers = []
        for day in (5, 6, 7):
            booking = env.book(1, day, 10, 11, year=2027)
            numbers.append(env.svc.invoice_for(booking.id).number)
            self.assertEqual(booking.invoice_number, numbers[-1])
        self.assertEqual(numbers, ["INV-2027-00001", "INV-2027-00002", "INV-2027-00003"])
        self.assertEqual(env.svc.invoice_for(booking.id).issued_at, env.clock.now())
        west = Env(offset=-300, now=datetime(2027, 1, 1, 2, 0, tzinfo=UTC))
        booking = west.book(1, 8, 10, 11, year=2027)
        self.assertEqual(west.svc.invoice_for(booking.id).number, "INV-2026-00001")
        mid = Env(now=datetime(2026, 6, 15, 10, 0, tzinfo=UTC))
        booking = mid.book(6, 20, 10, 11)
        self.assertEqual(mid.svc.invoice_for(booking.id).number, "INV-2026-00001")

    def test_cp26_money_format(self):
        table = {123456: "1,234.56", 5: "0.05", -5: "-0.05", -123456: "-1,234.56",
                 100000000: "1,000,000.00", 0: "0.00", 99999: "999.99", 100000: "1,000.00",
                 -100: "-1.00"}
        for minor, text in table.items():
            self.assertEqual(money.format_money(minor), text, minor)

    # ---- storage and CLI ------------------------------------------------
    def test_cp27_json_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "store.json")
            env = Env(offset=120, store=storage.JsonStore(path), now=datetime(2026, 4, 1, 9, 0, tzinfo=UTC))
            first = env.book(4, 14, 10, 12, customer="gold", extras={"catering": 4, "projector": 1},
                             promo_code="SPRING15")
            invoice = env.svc.invoice_for(first.id)
            env.clock.set(datetime(2026, 4, 10, 9, 0, tzinfo=UTC))
            cancelled = env.svc.cancel(first.id)
            self.assertEqual(cancelled.status, "cancelled")
            second = env.book(4, 20, 10, 11)
            reopened = storage.JsonStore(path)
            loaded = reopened.get_booking(first.id)
            self.assertIsNotNone(loaded.start.tzinfo)
            self.assertEqual(loaded, cancelled)
            self.assertEqual(reopened.get_booking(second.id), second)
            self.assertEqual(reopened.get_invoice(first.id), invoice)
            self.assertEqual(reopened.get_customer("gold"), M.Customer("gold", "Gold", "gold"))
            self.assertEqual(sorted(b.id for b in reopened.all_bookings()), sorted([first.id, second.id]))
            svc2 = svcmod.BookingService(env.venue, reopened, env.clock)
            third = svc2.book("hall", "c1", env.t(4, 21, 10), env.t(4, 21, 11), 5)
            self.assertEqual(svc2.invoice_for(third.id).number, "INV-2026-00003")
            self.assertNotIn(third.id, (first.id, second.id))
            bad = os.path.join(tmp, "bad.json")
            with open(bad, "w") as handle:
                handle.write("{not json")
            with self.assertRaises(E.StorageError):
                storage.JsonStore(bad)

    def test_cp28_cli_quote(self):
        def run(*argv):
            out, err = io.StringIO(), io.StringIO()
            code = cli.main(list(argv), out=out, err=err)
            return code, out.getvalue(), err.getvalue()

        code, out, _ = run("quote", "--room", "hall", "--start", "2026-06-12T23:00",
                           "--end", "2026-06-13T01:00", "--tier", "gold", "--extra", "projector=1")
        self.assertEqual(code, 0)
        self.assertEqual(out, "Room hire: 240.00\nDiscount: -24.00\nExtras: 25.00\nNet: 241.00\n")
        code, out, _ = run("quote", "--room", "studio", "--start", "2026-06-10T09:00Z",
                           "--end", "2026-06-10T11:00Z")
        self.assertEqual((code, out), (0, "Room hire: 120.00\nNet: 120.00\n"))
        code, out, _ = run("quote", "--room", "studio", "--start", "2026-06-10T10:00+02:00",
                           "--end", "2026-06-10T11:00+02:00", "--extra", "projector=1",
                           "--extra", "catering=10")
        self.assertEqual((code, out), (0, "Room hire: 60.00\nExtras: 145.00\nNet: 205.00\n"))
        code, out, err = run("quote", "--room", "hall", "--start", "2026-06-10T10:00",
                             "--end", "2026-06-10T11:00", "--extra", "projector")
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("error:"))
        code, out, err = run("quote", "--room", "nope", "--start", "2026-06-10T10:00",
                             "--end", "2026-06-10T11:00")
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("error:"))


if __name__ == "__main__":
    unittest.main()
