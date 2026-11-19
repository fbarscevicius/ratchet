"""Hidden checkpoint tests. Test names start with test_cpNN, NN is the checkpoint number."""

import io
import os
import tempfile
import unittest
from datetime import date, timedelta

import depot.cli as cli
import depot.errors as E
import depot.models as M
import depot.money as money
import depot.storage as storage
from depot.catalog import Catalog
from depot.clock import FixedClock
from depot.service import Warehouse

TODAY = date(2026, 9, 1)
SHIP = date(2026, 9, 3)


def prod(sku, price=1000, **fields):
    return M.Product(sku, sku.title(), price, **fields)


class Env:
    def __init__(self, products, customers=(), today=TODAY, store=None):
        self.catalog = Catalog(products)
        self.store = store if store is not None else storage.InMemoryStore()
        self.clock = FixedClock(today)
        self.wh = Warehouse(self.catalog, self.store, self.clock)
        for customer in customers or (M.Customer("C1", "Plain Cafe"),):
            self.store.add_customer(customer)

    def order(self, lines, customer="C1", ship_on=SHIP):
        return self.wh.place_order(customer, lines, ship_on)

    def allocate(self, lines, customer="C1", ship_on=SHIP):
        order = self.order(lines, customer, ship_on)
        self.wh.allocate(order.id)
        return self.wh.get_order(order.id)

    def allocs(self, order):
        return sorted((a.lot_code, a.quantity) for a in self.store.allocations(order_id=order.id))

    def quote(self, lines, customer="C1"):
        return self.wh.quote(customer, lines)


class Checkpoints(unittest.TestCase):
    # ---- stock levels and replenishment -------------------------------
    def test_cp01_available_stock(self):
        env = Env([prod("BEAN"), prod("RICE")])
        env.wh.receive("L1", "BEAN", 100, "PF-01-01")
        env.wh.receive("L2", "BEAN", 40, "QA-02-01")
        env.wh.receive("L3", "BEAN", 25, "RS-03-04")
        env.wh.receive("R1", "RICE", 10, "PF-05-01")
        self.assertEqual((env.wh.on_hand("BEAN"), env.wh.available("BEAN")), (165, 125))
        order = env.allocate([("BEAN", 30)])
        self.assertEqual((env.wh.on_hand("BEAN"), env.wh.allocated("BEAN"), env.wh.available("BEAN")),
                         (165, 30, 95))
        self.assertEqual(env.wh.available("RICE"), 10)
        env.wh.ship(order.id)
        self.assertEqual((env.wh.on_hand("BEAN"), env.wh.allocated("BEAN"), env.wh.available("BEAN")),
                         (135, 0, 95))
        env.wh.adjust("L2", 0)
        self.assertEqual((env.wh.on_hand("BEAN"), env.wh.available("BEAN")), (95, 95))

    def test_cp02_replenish_uses_available(self):
        env = Env([prod("A", reorder_point=50, reorder_qty=200), prod("B", reorder_point=50, reorder_qty=100),
                   prod("C", reorder_point=50, reorder_qty=100), prod("D", reorder_point=50, reorder_qty=0)])
        env.wh.receive("A1", "A", 30, "PF-01-01")
        env.wh.receive("A2", "A", 60, "QA-01-02")
        env.wh.receive("B1", "B", 120, "PF-01-03")
        env.wh.receive("CC1", "C", 70, "PF-01-04")
        env.allocate([("B", 80)])
        self.assertEqual(env.wh.replenishment(), [M.Suggestion("A", 30, 200), M.Suggestion("B", 40, 100)])

    def test_cp03_reorder_at_point(self):
        env = Env([prod("P", reorder_point=48, reorder_qty=96), prod("Q", reorder_point=48, reorder_qty=96),
                   prod("R", reorder_point=0, reorder_qty=24), prod("S", reorder_point=12, reorder_qty=0)])
        env.wh.receive("P1", "P", 48, "PF-01-01")
        env.wh.receive("Q1", "Q", 49, "PF-01-02")
        self.assertEqual(env.wh.replenishment(), [M.Suggestion("P", 48, 96), M.Suggestion("R", 0, 24)])

    # ---- units and pack sizes ------------------------------------------
    def test_cp04_pack_units(self):
        env = Env([prod("NAP", 115, inner_qty=10, inners_per_case=6), prod("TIN", 389, inners_per_case=6),
                   prod("BOX", 250)])
        env.wh.receive("N1", "NAP", 500, "PF-01-01")
        env.wh.receive("T1", "TIN", 60, "PF-01-02")
        env.wh.receive("X1", "BOX", 50, "PF-01-03")
        order = env.order([("NAP", 3, "INNER"), ("TIN", 2, "case"), ("BOX", 7)])
        self.assertEqual([(l.sku, l.quantity, l.uom, l.eaches) for l in order.lines],
                         [("NAP", 3, "INNER", 30), ("TIN", 2, "CASE", 12), ("BOX", 7, "EA", 7)])
        env.wh.allocate(order.id)
        stored = env.wh.get_order(order.id)
        self.assertEqual([l.allocated for l in stored.lines], [30, 12, 7])
        self.assertEqual(env.allocs(order), [("N1", 30), ("T1", 12), ("X1", 7)])
        env.wh.ship(order.id)
        self.assertEqual((env.store.get_lot("N1").quantity, env.store.get_lot("T1").quantity), (470, 48))
        quote = env.quote([("NAP", 2, "inner"), ("TIN", 1, "CASE"), ("BOX", 4, "EA")])
        self.assertEqual([(l.sku, l.eaches, l.gross_cents) for l in quote.lines],
                         [("NAP", 20, 2300), ("TIN", 6, 2334), ("BOX", 4, 1000)])
        for bad in [("NAP", 0, "INNER"), ("NAP", 2, "PALLET"), ("NAP", 1.5, "INNER"), ("NAP", -1, "CASE")]:
            with self.assertRaises(E.ValidationError):
                env.order([bad])
            with self.assertRaises(E.ValidationError):
                env.quote([bad])

    def test_cp05_case_eaches(self):
        env = Env([prod("CRISP", 45, inner_qty=6, inners_per_case=4), prod("NAP", 115, inner_qty=10, inners_per_case=6)])
        env.wh.receive("K1", "CRISP", 100, "PF-01-01")
        env.wh.receive("N1", "NAP", 200, "PF-01-02")
        order = env.order([("CRISP", 2, "CASE"), ("NAP", 1, "CASE")])
        self.assertEqual([l.eaches for l in order.lines], [48, 60])
        env.wh.allocate(order.id)
        self.assertEqual(env.allocs(order), [("K1", 48), ("N1", 60)])
        env.wh.ship(order.id)
        self.assertEqual((env.wh.on_hand("CRISP"), env.wh.on_hand("NAP")), (52, 140))
        line = env.quote([("CRISP", 3, "CASE")]).lines[0]
        self.assertEqual((line.eaches, line.gross_cents), (72, 3240))

    def test_cp06_case_only(self):
        env = Env([prod("SACK", 1895, tax_class="zero", case_only=True),
                   prod("DRUM", 4200, case_only=True, inners_per_case=4), prod("OIL", 1240, inners_per_case=4)])
        for bad in [("SACK", 2), ("SACK", 2, "EA"), ("SACK", 1, "INNER"), ("DRUM", 4, "ea")]:
            with self.assertRaises(E.ValidationError):
                env.order([bad])
            with self.assertRaises(E.ValidationError):
                env.quote([bad])
        with self.assertRaises(E.ValidationError):
            env.order([("OIL", 3), ("SACK", 1)])
        order = env.order([("SACK", 3, "CASE"), ("DRUM", 2, "case"), ("OIL", 3)])
        self.assertEqual([(l.uom, l.eaches) for l in order.lines], [("CASE", 3), ("CASE", 8), ("EA", 3)])
        quote = env.quote([("DRUM", 1, "CASE"), ("OIL", 2, "INNER")])
        self.assertEqual([l.eaches for l in quote.lines], [4, 2])

    def test_cp07_no_round_up(self):
        env = Env([prod("NAP", 115, inner_qty=10, inners_per_case=6)])
        env.wh.receive("N1", "NAP", 100, "PF-01-01")
        order = env.order([("NAP", 7)])
        self.assertEqual((order.lines[0].quantity, order.lines[0].eaches), (7, 7))
        env.wh.allocate(order.id)
        self.assertEqual(env.allocs(order), [("N1", 7)])
        self.assertEqual([p.quantity for p in env.wh.pick_list(order.id)], [7])
        invoice = env.wh.ship(order.id)
        self.assertEqual((invoice.lines[0].eaches, invoice.lines[0].gross_cents), (7, 805))
        self.assertEqual(env.store.get_lot("N1").quantity, 93)
        self.assertEqual(env.quote([("NAP", 13, "EA")]).lines[0].eaches, 13)

    def test_cp08_break_counts_eaches(self):
        env = Env([prod("NAP", 115, inner_qty=10, inners_per_case=6)])
        line = env.quote([("NAP", 12, "INNER")]).lines[0]
        self.assertEqual((line.eaches, line.gross_cents, line.discount_cents, line.net_cents), (120, 13800, 414, 13386))
        line = env.quote([("NAP", 11, "INNER")]).lines[0]
        self.assertEqual((line.discount_cents, line.net_cents), (0, 12650))
        line = env.quote([("NAP", 30, "INNER")]).lines[0]
        self.assertEqual((line.eaches, line.discount_cents, line.net_cents), (300, 1035, 33465))

    # ---- allocation ------------------------------------------------------
    def test_cp09_partial_backorder(self):
        env = Env([prod("A"), prod("B"), prod("C")])
        env.wh.receive("LA1", "A", 30, "PF-01-01")
        env.wh.receive("LA2", "A", 15, "RS-02-01")
        env.wh.receive("LB1", "B", 20, "PF-01-02")
        order = env.order([("A", 60), ("C", 5), ("B", 20)])
        result = env.wh.allocate(order.id)
        self.assertEqual(result.status, "partial")
        stored = env.wh.get_order(order.id)
        self.assertEqual(stored.status, "partial")
        self.assertEqual([(l.allocated, l.backordered) for l in stored.lines], [(45, 15), (0, 5), (20, 0)])
        self.assertEqual(env.allocs(order), [("LA1", 30), ("LA2", 15), ("LB1", 20)])
        invoice = env.wh.ship(order.id)
        self.assertEqual([(l.sku, l.eaches) for l in invoice.lines], [("A", 45), ("B", 20)])
        shipped = env.wh.get_order(order.id)
        self.assertEqual(shipped.status, "shipped")
        self.assertEqual([(l.shipped, l.backordered) for l in shipped.lines], [(45, 15), (0, 5), (20, 0)])
        full = Env([prod("A")])
        full.wh.receive("LA1", "A", 30, "PF-01-01")
        done = full.allocate([("A", 30)])
        self.assertEqual((done.status, done.lines[0].allocated, done.lines[0].backordered), ("allocated", 30, 0))
        nothing = Env([prod("A")])
        empty = nothing.allocate([("A", 4)])
        self.assertEqual((empty.status, empty.lines[0].allocated, empty.lines[0].backordered), ("partial", 0, 4))
        with self.assertRaises(E.ValidationError):
            nothing.wh.ship(empty.id)

    def test_cp10_ship_complete(self):
        customers = (M.Customer("SC", "Banquet Hall", ship_complete=True), M.Customer("C1", "Plain Cafe"))
        env = Env([prod("A"), prod("B")], customers=customers)
        env.wh.receive("LA1", "A", 30, "PF-01-01")
        env.wh.receive("LB1", "B", 10, "PF-01-02")
        order = env.order([("B", 5), ("A", 40)], customer="SC")
        with self.assertRaises(E.InsufficientStock):
            env.wh.allocate(order.id)
        stored = env.wh.get_order(order.id)
        self.assertEqual(stored.status, "open")
        self.assertEqual([l.allocated for l in stored.lines], [0, 0])
        self.assertEqual(env.store.allocations(order_id=order.id), [])
        self.assertEqual(env.wh.allocated("B"), 0)
        complete = env.allocate([("B", 5), ("A", 30)], customer="SC")
        self.assertEqual((complete.status, [l.allocated for l in complete.lines]), ("allocated", [5, 30]))

    def test_cp11_min_life(self):
        customers = (M.Customer("C1", "Plain Cafe"), M.Customer("FUSSY", "Deli", min_life_days=20),
                     M.Customer("ZERO", "Soup Kitchen", min_life_days=0))
        env = Env([prod("MILK", 189, perishable=True)], customers=customers)
        received = date(2026, 8, 20)
        for code, days in [("M7", 7), ("M6", 6), ("M0", 0), ("M20", 20), ("M19", 19)]:
            env.wh.receive(code, "MILK", 10, "PF-01-0" + str(len(code)), expires_on=SHIP + timedelta(days=days),
                           received_on=received)
        zero = env.allocate([("MILK", 4)], customer="ZERO")
        self.assertEqual(env.allocs(zero), [("M0", 4)])
        plain = env.allocate([("MILK", 10)])
        self.assertEqual(env.allocs(plain), [("M7", 10)])
        late = env.allocate([("MILK", 3)], ship_on=SHIP + timedelta(days=1))
        self.assertEqual(env.allocs(late), [("M19", 3)])
        fussy = env.allocate([("MILK", 5)], customer="FUSSY")
        self.assertEqual(env.allocs(fussy), [("M20", 5)])

    def test_cp12_pick_walk(self):
        places = {"S1": "RS-01-05", "S2": "PF-02-03", "S3": "PF-02-07", "S4": "PF-01-09", "S5": "PF-01-02",
                  "S6": "PF-03-01", "S7": "RS-02-08", "S8": "PF-04-04", "S9": "PF-04-04", "S11": "RS-02-02"}
        env = Env([prod(sku) for sku in sorted(places) + ["S10"]])
        for sku, place in places.items():
            env.wh.receive("L" + sku, sku, 10, place)
        env.wh.receive("Q1", "S1", 10, "QA-01-01")
        env.wh.receive("K2", "S10", 10, "PF-05-10")
        env.wh.receive("K1", "S10", 10, "PF-05-10")
        order = env.allocate([("S9", 1), ("S1", 1), ("S10", 15), ("S3", 1), ("S7", 1), ("S5", 1), ("S2", 1),
                              ("S11", 1), ("S8", 1), ("S6", 1), ("S4", 1)])
        got = [(p.location, p.sku, p.lot_code, p.quantity) for p in env.wh.pick_list(order.id)]
        self.assertEqual(got, [
            ("PF-01-02", "S5", "LS5", 1), ("PF-01-09", "S4", "LS4", 1),
            ("PF-02-07", "S3", "LS3", 1), ("PF-02-03", "S2", "LS2", 1),
            ("PF-03-01", "S6", "LS6", 1), ("PF-04-04", "S8", "LS8", 1), ("PF-04-04", "S9", "LS9", 1),
            ("PF-05-10", "S10", "K1", 10), ("PF-05-10", "S10", "K2", 5),
            ("RS-01-05", "S1", "LS1", 1), ("RS-02-08", "S7", "LS7", 1), ("RS-02-02", "S11", "LS11", 1),
        ])

    # ---- pricing and tax ----------------------------------------------
    def test_cp13_discount_compound(self):
        customers = (M.Customer("D", "Contract Canteen", discount_bp=250), M.Customer("G", "Group", discount_bp=1000))
        env = Env([prod("W", 1999), prod("V", 333), prod("U", 105)], customers=customers)
        line = env.quote([("W", 150)], customer="D").lines[0]
        self.assertEqual((line.gross_cents, line.discount_cents, line.net_cents), (299850, 16267, 283583))
        quote = env.quote([("V", 200), ("U", 10)], customer="G")
        self.assertEqual([(l.discount_cents, l.net_cents) for l in quote.lines], [(8458, 58142), (105, 945)])
        env.wh.receive("WL", "W", 200, "PF-01-01")
        order = env.allocate([("W", 150)], customer="D")
        invoice = env.wh.ship(order.id)
        self.assertEqual((invoice.lines[0].discount_cents, invoice.lines[0].net_cents), (16267, 283583))

    def test_cp14_small_order_charge(self):
        customers = (M.Customer("C1", "Plain Cafe"), M.Customer("D10", "Group", discount_bp=1000))
        env = Env([prod("G", 1000, tax_class="zero"), prod("H", 14999, tax_class="zero"),
                   prod("J", 15000, tax_class="zero")], customers=customers)
        cases = [([("G", 14)], 995), ([("H", 1)], 995), ([("J", 1)], 0), ([("G", 15)], 0), ([("G", 18)], 0),
                 ([("G", 5), ("H", 1)], 0)]
        for lines, charge in cases:
            quote = env.quote(lines)
            self.assertEqual(quote.charge_cents, charge, lines)
            self.assertEqual(quote.total_cents, quote.goods_cents + quote.charge_cents + quote.tax_cents, lines)
        discounted = env.quote([("G", 16)], customer="D10")
        self.assertEqual((discounted.goods_cents, discounted.charge_cents), (14400, 995))
        env.wh.receive("GL", "G", 50, "PF-01-01")
        order = env.allocate([("G", 14)])
        invoice = env.wh.ship(order.id)
        self.assertEqual(invoice.charge_cents, 995)
        self.assertEqual(invoice.total_cents, invoice.goods_cents + invoice.charge_cents + invoice.tax_cents)

    def test_cp15_tax_per_class(self):
        env = Env([prod("TA", 1002), prod("TB", 2002), prod("TC", 3002), prod("RA", 250, tax_class="reduced"),
                   prod("RB", 1010, tax_class="reduced"), prod("RC", 1000, tax_class="reduced"),
                   prod("ZA", 20000, tax_class="zero")])
        quote = env.quote([("TA", 1), ("TB", 1), ("TC", 1), ("ZA", 1)])
        self.assertEqual((quote.goods_cents, quote.charge_cents, quote.tax_cents, quote.total_cents),
                         (26006, 0, 1201, 27207))
        self.assertEqual(env.quote([("RA", 1), ("RB", 1), ("ZA", 1)]).tax_cents, 63)
        self.assertEqual(env.quote([("RA", 1), ("RC", 1), ("ZA", 1)]).tax_cents, 62)
        self.assertEqual(env.quote([("TA", 1), ("TB", 1), ("TC", 1), ("RA", 1), ("RB", 1), ("ZA", 1)]).tax_cents, 1264)
        for sku in ("TA", "TB", "TC", "ZA"):
            env.wh.receive("L" + sku, sku, 5, "PF-01-01")
        order = env.allocate([("TA", 1), ("TB", 1), ("TC", 1), ("ZA", 1)])
        self.assertEqual(env.wh.ship(order.id).tax_cents, 1201)

    def test_cp16_charge_standard_rated(self):
        env = Env([prod("Z", 1000, tax_class="zero"), prod("R", 1000, tax_class="reduced"), prod("S", 1002)])
        quote = env.quote([("Z", 5)])
        self.assertGreater(quote.charge_cents, 0)
        self.assertEqual(quote.tax_cents, money.percent_bp(quote.charge_cents, 2000))
        self.assertEqual(quote.total_cents, 5000 + quote.charge_cents + quote.tax_cents)
        quote = env.quote([("R", 5)])
        self.assertEqual(quote.tax_cents, 250 + money.percent_bp(quote.charge_cents, 2000))
        quote = env.quote([("S", 3)])
        self.assertEqual(quote.tax_cents, money.percent_bp(3006 + quote.charge_cents, 2000))

    def test_cp17_tax_export(self):
        customers = (M.Customer("EX", "Island Stores", discount_bp=500, export=True), M.Customer("C1", "Plain Cafe"))
        env = Env([prod("STD", 1000), prod("RED", 1000, tax_class="reduced")], customers=customers)
        quote = env.quote([("STD", 10)], customer="EX")
        self.assertEqual(quote.goods_cents, 9500)
        self.assertGreater(quote.charge_cents, 0)
        self.assertEqual((quote.tax_cents, quote.total_cents), (0, quote.goods_cents + quote.charge_cents))
        big = env.quote([("STD", 30), ("RED", 10)], customer="EX")
        self.assertEqual((big.goods_cents, big.charge_cents, big.tax_cents, big.total_cents), (38000, 0, 0, 38000))
        self.assertGreater(env.quote([("STD", 30), ("RED", 10)]).tax_cents, 0)
        env.wh.receive("SL", "STD", 50, "PF-01-01")
        order = env.allocate([("STD", 10)], customer="EX")
        invoice = env.wh.ship(order.id)
        self.assertGreater(invoice.charge_cents, 0)
        self.assertEqual((invoice.tax_cents, invoice.total_cents), (0, invoice.goods_cents + invoice.charge_cents))

    # ---- returns ---------------------------------------------------------
    def test_cp18_returns_faulty(self):
        env = Env([prod("K", 500), prod("F", 300, perishable=True)])
        env.wh.receive("K-100", "K", 50, "PF-01-01", received_on=date(2026, 8, 10))
        env.wh.receive("F-200", "F", 50, "PF-01-02", expires_on=date(2026, 11, 30), received_on=date(2026, 8, 12))
        order = env.allocate([("K", 20), ("F", 10)])
        env.wh.ship(order.id)
        env.clock.advance(5)
        note = env.wh.return_goods(order.id, "K-100", 4, faulty=True)
        self.assertEqual((note.sku, note.quantity, note.faulty, note.value_cents, note.fee_cents, note.credit_cents),
                         ("K", 4, True, 2000, 0, 2000))
        self.assertEqual(env.store.get_lot("K-100").quantity, 30)
        held = env.store.get_lot("K-100-QA")
        self.assertEqual((held.sku, held.location, held.quantity, held.received_on, held.expires_on),
                         ("K", "QA-01-01", 4, date(2026, 8, 10), None))
        env.wh.return_goods(order.id, "K-100", 2, faulty=True)
        self.assertEqual(env.store.get_lot("K-100-QA").quantity, 6)
        self.assertEqual(env.store.get_lot("K-100").quantity, 30)
        self.assertEqual(env.wh.on_hand("K"), 36)
        with self.assertRaises(E.ReturnRefused):
            env.wh.return_goods(order.id, "F-200", 3)
        self.assertEqual(env.store.get_lot("F-200").quantity, 40)
        note = env.wh.return_goods(order.id, "F-200", 3, faulty=True)
        self.assertEqual((note.value_cents, note.fee_cents, note.credit_cents), (900, 0, 900))
        held = env.store.get_lot("F-200-QA")
        self.assertEqual((held.location, held.quantity, held.expires_on), ("QA-01-01", 3, date(2026, 11, 30)))
        self.assertEqual(env.store.get_lot("F-200").quantity, 40)
        self.assertEqual(len(env.wh.credit_notes(order.id)), 3)

    def test_cp19_credit_paid_price(self):
        env = Env([prod("Q", 1999), prod("U", 105), prod("HV", 101)],
                  customers=(M.Customer("D", "Contract Canteen", discount_bp=250),))
        env.wh.receive("Q1", "Q", 200, "PF-01-01")
        env.wh.receive("U1", "U", 50, "PF-01-02")
        env.wh.receive("H1", "HV", 50, "PF-01-03")
        order = env.allocate([("Q", 150), ("U", 10), ("HV", 10)], customer="D")
        invoice = env.wh.ship(order.id)
        lines = {line.sku: line for line in invoice.lines}
        env.clock.advance(3)
        note = env.wh.return_goods(order.id, "Q1", 7, faulty=True)
        self.assertEqual(note.value_cents, money.round_half_even(lines["Q"].net_cents * 7, lines["Q"].eaches))
        self.assertLess(note.value_cents, 7 * 1999)
        note = env.wh.return_goods(order.id, "U1", 3, faulty=True)
        self.assertEqual((note.value_cents, note.credit_cents), (307, 307))
        note = env.wh.return_goods(order.id, "H1", 1, faulty=True)
        self.assertEqual(note.value_cents, 98)

    def test_cp20_restock_fee_default(self):
        customers = (M.Customer("C1", "Plain Cafe"), M.Customer("N", "Negotiated", restock_fee_bp=1250),
                     M.Customer("Z", "No Fee", restock_fee_bp=0))
        env = Env([prod("K", 500), prod("K2", 401)], customers=customers)
        env.wh.receive("K-1", "K", 100, "PF-01-01")
        env.wh.receive("K2-1", "K2", 100, "PF-01-02")
        plain = env.allocate([("K", 20), ("K2", 10)])
        env.wh.ship(plain.id)
        env.clock.advance(2)
        note = env.wh.return_goods(plain.id, "K-1", 4)
        self.assertEqual((note.faulty, note.value_cents, note.fee_cents, note.credit_cents), (False, 2000, 200, 1800))
        note = env.wh.return_goods(plain.id, "K2-1", 5)
        self.assertEqual((note.value_cents, note.fee_cents, note.credit_cents), (2005, 200, 1805))
        self.assertEqual(env.store.get_lot("K-1").quantity, 84)
        negotiated = env.allocate([("K", 10)], customer="N")
        env.wh.ship(negotiated.id)
        note = env.wh.return_goods(negotiated.id, "K-1", 3)
        self.assertEqual((note.value_cents, note.fee_cents, note.credit_cents), (1500, 188, 1312))
        free = env.allocate([("K", 10)], customer="Z")
        env.wh.ship(free.id)
        note = env.wh.return_goods(free.id, "K-1", 3)
        self.assertEqual((note.fee_cents, note.credit_cents), (0, 1500))

    def test_cp21_return_window(self):
        env = Env([prod("K", 500), prod("M", 700)])
        env.wh.receive("K-1", "K", 100, "PF-01-01")
        env.wh.receive("M-1", "M", 100, "PF-01-02")
        first = env.allocate([("K", 20)], ship_on=TODAY)
        second = env.allocate([("K", 10)], ship_on=TODAY)
        waiting = env.allocate([("M", 5)], ship_on=TODAY)
        with self.assertRaises(E.ValidationError):
            env.wh.return_goods(waiting.id, "M-1", 1, faulty=True)
        env.wh.ship(first.id)
        env.wh.ship(second.id)
        env.clock.set(TODAY + timedelta(days=30))
        env.wh.return_goods(first.id, "K-1", 5, faulty=True)
        for lot, qty in [("K-1", 16), ("M-1", 1), ("K-1", 0)]:
            with self.assertRaises(E.ValidationError):
                env.wh.return_goods(first.id, lot, qty, faulty=True)
        env.wh.return_goods(first.id, "K-1", 15, faulty=True)
        with self.assertRaises(E.ValidationError):
            env.wh.return_goods(first.id, "K-1", 1, faulty=True)
        env.clock.set(TODAY + timedelta(days=31))
        with self.assertRaises(E.ReturnRefused):
            env.wh.return_goods(second.id, "K-1", 1, faulty=True)

    # ---- allocation order --------------------------------------------
    def test_cp22_allocation_tiebreak(self):
        env = Env([prod("N"), prod("P", perishable=True)])
        env.wh.receive("ZZ-9", "N", 10, "PF-01-01", received_on=date(2026, 8, 1))
        env.wh.receive("AA-1", "N", 10, "PF-01-02", received_on=date(2026, 8, 15))
        expiry = date(2026, 12, 1)
        env.wh.receive("MM-5", "P", 10, "PF-02-01", expires_on=expiry, received_on=date(2026, 8, 20))
        env.wh.receive("BB-2", "P", 10, "PF-02-02", expires_on=expiry, received_on=date(2026, 8, 25))
        env.wh.receive("CC-3", "P", 10, "PF-02-03", expires_on=expiry, received_on=date(2026, 8, 20))
        env.wh.receive("AA-0", "P", 10, "PF-02-04", expires_on=date(2026, 12, 5), received_on=date(2026, 8, 1))
        order = env.allocate([("N", 12), ("P", 25)])
        self.assertEqual(env.allocs(order), [("AA-1", 2), ("BB-2", 5), ("CC-3", 10), ("MM-5", 10), ("ZZ-9", 10)])

    def test_cp23_fefo_across_zones(self):
        env = Env([prod("P", perishable=True)])
        env.wh.receive("PF1", "P", 10, "PF-01-01", expires_on=date(2026, 11, 1), received_on=date(2026, 8, 1))
        env.wh.receive("RS1", "P", 10, "RS-05-05", expires_on=date(2026, 10, 15), received_on=date(2026, 8, 10))
        first = env.allocate([("P", 8)])
        self.assertEqual(env.allocs(first), [("RS1", 8)])
        second = env.allocate([("P", 7)])
        self.assertEqual(env.allocs(second), [("PF1", 5), ("RS1", 2)])

    # ---- storage and command line -------------------------------------
    def test_cp24_json_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "depot.json")
            special = M.Customer("SC", "Banquet Hall", discount_bp=150, min_life_days=10, ship_complete=True,
                                 restock_fee_bp=500)
            env = Env([prod("A", 250), prod("B", 400, perishable=True)],
                      customers=(M.Customer("C1", "Plain Cafe"), special), store=storage.JsonStore(path))
            env.wh.receive("LA1", "A", 100, "PF-01-01")
            env.wh.receive("LB1", "B", 40, "RS-02-03", expires_on=date(2026, 10, 30), received_on=date(2026, 8, 30))
            first = env.allocate([("A", 30), ("B", 5)])
            second = env.allocate([("A", 10)], customer="SC")
            invoice = env.wh.ship(second.id)
            picks = env.wh.pick_list(first.id)
            reopened = storage.JsonStore(path)
            self.assertEqual(reopened.get_order(first.id), first)
            self.assertEqual(reopened.get_order(second.id), second)
            for order in (first, second):
                self.assertEqual(reopened.allocations(order_id=order.id), env.store.allocations(order_id=order.id))
            self.assertEqual(reopened.get_invoice(invoice.number), invoice)
            self.assertEqual(reopened.get_customer("SC"), special)
            self.assertEqual(reopened.get_lot("LB1"), env.store.get_lot("LB1"))
            again = Warehouse(env.catalog, reopened, env.clock)
            self.assertEqual(again.allocated("A"), 30)
            self.assertEqual(again.pick_list(first.id), picks)
            third = again.place_order("C1", [("A", 5)], SHIP)
            self.assertNotIn(third.id, (first.id, second.id))
            again.allocate(third.id)
            self.assertEqual(again.ship(third.id).number, "INV-000002")
            line = M.OrderLine(sku="A", quantity=2, uom="INNER", eaches=12, allocated=10, shipped=0, backordered=2)
            stored = M.Order("SO-90000", "C1", SHIP, [line], status="partial", created_on=TODAY)
            reopened.add_order(stored)
            expected = M.Order("SO-90000", "C1", SHIP, [M.OrderLine(sku="A", quantity=2, uom="INNER", eaches=12,
                                                                    allocated=10, shipped=0, backordered=2)],
                               status="partial", created_on=TODAY)
            self.assertEqual(storage.JsonStore(path).get_order("SO-90000"), expected)
            bad = os.path.join(tmp, "bad.json")
            with open(bad, "w") as handle:
                handle.write("{not json")
            with self.assertRaises(E.StorageError):
                storage.JsonStore(bad)

    def test_cp25_cli_quote(self):
        def run(*argv):
            out, err = io.StringIO(), io.StringIO()
            code = cli.main(list(argv), out=out, err=err)
            return code, out.getvalue(), err.getvalue()

        code, out, _ = run("quote", "--line", "OIL-05=10", "--line", "TOM-25=12")
        self.assertEqual((code, out), (0, "OIL-05 x10: 124.00\nTOM-25 x12: 46.68\nGoods: 170.68\nTax: 24.80\n"
                                          "Total: 195.48\n"))
        code, out, _ = run("quote", "--line", "NAP-40=20")
        rows = out.splitlines()
        self.assertEqual((code, len(rows), rows[:2]), (0, 5, ["NAP-40 x20: 23.00", "Goods: 23.00"]))
        self.assertTrue(rows[2].startswith("Small order charge: "))
        self.assertTrue(rows[3].startswith("Tax: ") and rows[4].startswith("Total: "))
        for bad in (["--line", "OIL-05"], ["--line", "OIL-05=two"], ["--line", "NOPE=1"]):
            code, out, err = run("quote", *bad)
            self.assertEqual(code, 1, bad)
            self.assertTrue(err.startswith("error: "), bad)
        code, out, err = run("quote")
        self.assertEqual(code, 64)
        self.assertTrue(err.startswith("usage error: "))
        self.assertEqual(run("price", "TOM-25")[:2], (0, "TOM-25: 3.89 per each\n"))

    def test_cp26_break_table(self):
        env = Env([prod("BR", 100)])
        expected = {119: 0, 120: 360, 359: 1077, 360: 1800, 479: 2395, 480: 2400, 719: 3595, 720: 5760, 1000: 8000}
        for eaches, discount in expected.items():
            line = env.quote([("BR", eaches)]).lines[0]
            self.assertEqual((line.discount_cents, line.net_cents), (discount, eaches * 100 - discount), eaches)

    def test_cp27_argument_names(self):
        import inspect
        listed = {
            "receive": ["lot_code", "sku", "quantity", "location", "expires_on", "received_on"],
            "on_hand": ["sku"], "allocated": ["sku"], "available": ["sku"],
            "adjust": ["lot_code", "counted"],
            "place_order": ["customer_id", "lines", "ship_on"],
            "get_order": ["order_id"], "allocate": ["order_id"], "release": ["order_id"],
            "pick_list": ["order_id"], "quote": ["customer_id", "lines"],
            "ship": ["order_id"], "invoice_for": ["order_id"],
            "return_goods": ["order_id", "lot_code", "quantity", "faulty"],
            "credit_notes": ["order_id"],
        }
        found = {name: list(inspect.signature(getattr(Warehouse, name)).parameters)[1:] for name in listed}
        self.assertEqual(found, listed)

if __name__ == "__main__":
    unittest.main()
