"""Hidden checkpoint tests. Test names start with test_cpNN, NN is the checkpoint number."""

import importlib
import unittest
from datetime import date

import vetdesk.errors as E
from vetdesk.appointments import KINDS, day_list, ends_at
from vetdesk.clock import FixedClock
from vetdesk.models import Animal, Appointment, Owner, TreatmentLine
from vetdesk.service import ClinicDesk
from vetdesk.storage import InMemoryStore

TODAY = date(2026, 3, 2)  # a Monday
D = date(2026, 3, 10)


def mod(name):
    """Import a module of a release inside the test, so a missing one fails only its own tests."""
    return importlib.import_module("vetdesk." + name)


class Env:
    def __init__(self, today=TODAY):
        self.store = InMemoryStore()
        self.clock = FixedClock(today)
        self.desk = ClinicDesk(self.store, self.clock)
        self.desk.add_owner(Owner("o1", "Ruth Hale", "01632 960001"))
        self.desk.add_owner(Owner("o2", "Sam Cole", "01632 960002"))
        self.desk.add_owner(Owner("o3", "Ann Byrne", "01632 960003"))

    def animal(self, aid, species="dog", age=4, owner="o1", weight_g=None, born_on=None):
        born_on = born_on or date(2026 - age, 1, 1)
        self.desk.register(Animal(aid, aid.title(), species, born_on, owner, weight_g))
        return aid

    def appt(self, aid, day, kind="consult", codes=(), status="completed", start="09:00", vet="JM"):
        """An appointment put straight into the store, with its treatment lines."""
        appointment_id = f"A{len(self.store.appointments()) + 1:04d}"
        self.store.add_appointment(Appointment(appointment_id, aid, vet, day, start, kind, status))
        for code in codes:
            code, quantity = (code, 1) if isinstance(code, str) else code
            self.store.add_treatment(TreatmentLine(appointment_id, code, quantity))
        return appointment_id


def lines(invoice):
    return [(l.code, l.quantity, l.unit_pence, l.amount_pence) for l in invoice.lines]


def full_lines(invoice):
    return [(l.code, l.description, l.quantity, l.unit_pence, l.amount_pence) for l in invoice.lines]


def totals(invoice):
    return (invoice.net_pence, invoice.vat_pence, invoice.total_pence)


def fields(row, *names):
    return tuple(getattr(row, n) for n in names)


RX_FIELDS = ("id", "appointment_id", "animal_id", "drug", "tablets_per_dose", "doses_per_day", "days",
             "quantity", "repeats")
CLAIM_FIELDS = ("appointment_id", "insurer", "number", "claimed_pence", "excess_pence", "copay_pence",
                "insurer_pays_pence", "owner_pays_pence")


class Checkpoints(unittest.TestCase):
    # ---- release 1: invoices ---------------------------------------------
    def test_cp01_invoice_lines(self):
        inv = mod("invoices")
        env = Env()
        env.animal("rex")
        env.animal("tib", "cat")
        a = env.appt("rex", D, "consult", ["BLOOD", ("XRAY", 2), "CLAW"])
        invoice = inv.invoice_for(env.store, a)
        self.assertEqual(full_lines(invoice), [
            ("CONSULT", "Appointment: consult", 1, 4250, 4250),
            ("BLOOD", "Blood panel", 1, 8640, 8640),
            ("XRAY", "X-ray, per view", 2, 7422, 14844),
            ("CLAW", "Claw clip", 1, 948, 948)])
        self.assertEqual(totals(invoice), (28682, 5736, 34418))  # VAT once on the net, not per line
        self.assertEqual(fields(invoice, "number", "appointment_id", "owner_id", "issued_on"),
                         ("INV-A0001", "A0001", "o1", D))
        b = env.appt("tib", D, "surgery")
        self.assertEqual(lines(inv.invoice_for(env.store, b)), [("SURGERY", 1, 18500, 18500)])
        self.assertEqual(totals(inv.invoice_for(env.store, b)), (18500, 3700, 22200))
        with self.assertRaises(E.NotFound):
            inv.invoice_for(env.store, "A0999")

    def test_cp02_senior_discount(self):
        inv = mod("invoices")
        env = Env()
        env.animal("old", born_on=date(2018, 3, 10))
        env.animal("young", born_on=date(2018, 3, 11))
        env.animal("tom", "cat", age=7)
        env.animal("bun", "rabbit", born_on=date(2020, 3, 10))
        env.animal("kit", "rabbit", born_on=date(2020, 3, 11))
        env.animal("gran", age=9)
        invoice = inv.invoice_for(env.store, env.appt("old", D, "dental"))
        self.assertEqual(full_lines(invoice), [("DENTAL", "Appointment: dental", 1, 9750, 9750),
                                               ("SENIOR", "Senior pet discount", 1, -1462, -1462)])
        self.assertEqual(totals(invoice), (8288, 1658, 9946))
        self.assertEqual(lines(inv.invoice_for(env.store, env.appt("young", D, "dental"))),
                         [("DENTAL", 1, 9750, 9750)])
        self.assertEqual(lines(inv.invoice_for(env.store, env.appt("tom", D, "nurse"))),
                         [("NURSE", 1, 1800, 1800)])
        self.assertEqual(lines(inv.invoice_for(env.store, env.appt("bun", D, "nurse"))),
                         [("NURSE", 1, 1800, 1800), ("SENIOR", 1, -270, -270)])
        self.assertEqual(lines(inv.invoice_for(env.store, env.appt("kit", D, "nurse"))),
                         [("NURSE", 1, 1800, 1800)])
        invoice = inv.invoice_for(env.store, env.appt("gran", D, "consult", ["SCALE"]))
        self.assertEqual(lines(invoice), [("CONSULT", 1, 4250, 4250), ("SCALE", 1, 6543, 6543),
                                          ("SENIOR", 1, -638, -638)])
        self.assertEqual(totals(invoice), (10155, 2031, 12186))

    def test_cp03_no_show_invoice(self):
        inv = mod("invoices")
        env = Env()
        env.animal("rex", age=9)
        invoice = inv.invoice_for(env.store, env.appt("rex", D, "vaccination", status="no_show"))
        self.assertEqual(full_lines(invoice), [("NOSHOW", "Missed appointment", 1, 2000, 2000)])
        self.assertEqual(totals(invoice), (2000, 400, 2400))
        for status in ("booked", "arrived", "cancelled"):
            with self.assertRaises(E.ValidationError):
                inv.invoice_for(env.store, env.appt("rex", D, "consult", status=status))

    def test_cp04_owner_invoices(self):
        inv = mod("invoices")
        env = Env()
        env.animal("rex")
        env.animal("tib", "cat")
        env.animal("max", owner="o2")
        env.appt("rex", date(2026, 3, 3), "consult", start="10:00")
        env.appt("tib", date(2026, 3, 3), "nurse", status="no_show", start="09:30")
        env.appt("rex", date(2026, 3, 2), "vaccination", start="16:00")
        env.appt("tib", date(2026, 3, 2), "consult", status="cancelled", start="16:00")
        env.appt("max", date(2026, 3, 1), "consult")
        env.appt("tib", date(2026, 3, 4), "consult", status="booked")
        env.appt("rex", date(2026, 3, 3), "consult", start="09:30")
        found = inv.invoices_for_owner(env.store, "o1")
        self.assertEqual([i.number for i in found], ["INV-A0003", "INV-A0002", "INV-A0007", "INV-A0001"])
        self.assertEqual({i.owner_id for i in found}, {"o1"})
        self.assertEqual([i.number for i in inv.invoices_for_owner(env.store, "o2")], ["INV-A0005"])
        self.assertEqual(inv.invoices_for_owner(env.store, "o3"), [])
        with self.assertRaises(E.NotFound):
            inv.invoices_for_owner(env.store, "zz")

    # ---- release 1: reminders --------------------------------------------
    def test_cp05_booster_intervals(self):
        rem = mod("reminders")
        env = Env()
        env.animal("rex")
        env.animal("max")
        env.animal("tib", "cat")
        env.animal("bun", "rabbit")
        env.appt("rex", date(2025, 4, 10), "vaccination", ["VAC-DHP", "VAC-L4", "VAC-RAB"])
        env.appt("max", date(2025, 5, 5), "vaccination", ["VAC-KC"])
        env.appt("tib", date(2025, 6, 3), "vaccination", ["VAC-FLU"])
        env.appt("bun", date(2025, 7, 31), "vaccination", ["VAC-RHD"])
        due = lambda aid, code: rem.due_date(env.store, aid, code)
        self.assertEqual(due("rex", "VAC-DHP"), date(2028, 4, 10))
        self.assertEqual(due("rex", "VAC-L4"), date(2026, 4, 10))
        self.assertEqual(due("rex", "VAC-RAB"), date(2028, 4, 10))
        self.assertIsNone(due("rex", "VAC-KC"))
        self.assertEqual(due("max", "VAC-KC"), date(2026, 5, 5))
        self.assertEqual(due("tib", "VAC-FLU"), date(2026, 6, 3))
        self.assertEqual(due("bun", "VAC-RHD"), date(2026, 7, 31))
        for code in ("VAC-XYZ", "CLAW"):
            with self.assertRaises(E.ValidationError):
                due("rex", code)
        with self.assertRaises(E.NotFound):
            due("nobody", "VAC-L4")

    def test_cp06_month_end_and_latest(self):
        rem = mod("reminders")
        env = Env()
        env.animal("leap")
        env.animal("rex")
        env.appt("leap", date(2024, 2, 29), "vaccination", ["VAC-L4", "VAC-DHP"])
        self.assertEqual(rem.due_date(env.store, "leap", "VAC-L4"), date(2025, 2, 28))
        self.assertEqual(rem.due_date(env.store, "leap", "VAC-DHP"), date(2027, 2, 28))
        env.appt("rex", date(2025, 3, 10), "vaccination", ["VAC-L4"])
        env.appt("rex", date(2025, 9, 1), "vaccination", ["VAC-L4"], status="arrived")
        env.appt("rex", date(2025, 8, 20), "vaccination", ["VAC-KC"])
        env.appt("rex", date(2025, 1, 20), "vaccination", ["VAC-KC"])
        self.assertEqual(rem.due_date(env.store, "rex", "VAC-L4"), date(2026, 3, 10))
        self.assertEqual(rem.due_date(env.store, "rex", "VAC-KC"), date(2026, 8, 20))

    def test_cp07_reminder_window(self):
        rem = mod("reminders")
        env = Env()
        for aid, given in (("a", date(2025, 3, 1)), ("b", date(2025, 3, 2)), ("c", date(2025, 3, 23)),
                           ("d", date(2025, 3, 24)), ("e", date(2025, 2, 15))):
            env.animal(aid)
            env.appt(aid, given, "vaccination", ["VAC-L4"])
        found = rem.reminders(env.store, TODAY)
        self.assertEqual([fields(r, "animal_id", "owner_id", "code", "due_on") for r in found],
                         [("b", "o1", "VAC-L4", date(2026, 3, 2)), ("c", "o1", "VAC-L4", date(2026, 3, 23))])

    def test_cp08_already_booked(self):
        rem = mod("reminders")
        env = Env()
        booked = {"e": (date(2026, 4, 1), "vaccination", "booked"), "f": (date(2026, 4, 2), "vaccination", "booked"),
                  "g": (date(2026, 3, 5), "vaccination", "cancelled"), "h": (date(2026, 3, 4), "consult", "booked"),
                  "i": (TODAY, "vaccination", "booked"), "j": (date(2026, 3, 1), "vaccination", "booked")}
        for aid, (day, kind, status) in booked.items():
            env.animal(aid)
            env.appt(aid, date(2025, 3, 7), "vaccination", ["VAC-L4"] + (["VAC-KC"] if aid == "e" else []))
            env.appt(aid, day, kind, status=status)
        self.assertEqual([(r.animal_id, r.due_on) for r in rem.reminders(env.store, TODAY)],
                         [(aid, date(2026, 3, 7)) for aid in ("f", "g", "h", "j")])

    def test_cp09_reminder_order(self):
        rem = mod("reminders")
        env = Env()
        env.animal("a1", owner="o2")
        env.animal("z9")
        env.animal("b2")
        env.animal("c3")
        env.appt("a1", date(2025, 3, 5), "vaccination", ["VAC-L4"])
        env.appt("z9", date(2025, 3, 5), "vaccination", ["VAC-L4"])
        env.appt("b2", date(2025, 3, 5), "vaccination", ["VAC-L4", "VAC-KC"])
        env.appt("c3", date(2023, 3, 3), "vaccination", ["VAC-DHP"])
        found = rem.reminders(env.store, TODAY)
        self.assertEqual([fields(r, "animal_id", "owner_id", "code", "due_on") for r in found], [
            ("c3", "o1", "VAC-DHP", date(2026, 3, 3)),
            ("b2", "o1", "VAC-KC", date(2026, 3, 5)),
            ("b2", "o1", "VAC-L4", date(2026, 3, 5)),
            ("z9", "o1", "VAC-L4", date(2026, 3, 5)),
            ("a1", "o2", "VAC-L4", date(2026, 3, 5))])

    # ---- release 1: existing code the documents correct --------------------
    def test_cp10_dental_length(self):
        env = Env()
        env.animal("rex")
        env.animal("tib", "cat")
        day = date(2026, 3, 3)
        self.assertEqual(KINDS["dental"], (60, 9750))
        dental = env.desk.book("rex", "JM", day, "10:00", "dental")
        self.assertEqual(ends_at(dental), "11:00")
        with self.assertRaises(E.ValidationError):
            env.desk.book("tib", "JM", day, "10:45", "consult")
        env.desk.book("tib", "JM", day, "11:00", "consult")
        self.assertEqual([(r.start, r.end) for r in day_list(env.store, day)], [("10:00", "11:00"), ("11:00", "11:15")])

    def test_cp11_booking_horizon(self):
        env = Env()
        env.animal("rex")
        self.assertEqual(env.desk.book("rex", "JM", TODAY, "09:00", "consult").status, "booked")
        self.assertEqual(env.desk.book("rex", "JM", date(2026, 4, 27), "09:00", "consult").status, "booked")
        with self.assertRaises(E.ValidationError):
            env.desk.book("rex", "JM", date(2026, 4, 28), "09:00", "consult")

    def test_cp12_day_list_numbers(self):
        env = Env()
        for aid in ("rex", "tib", "max", "bo"):
            env.animal(aid)
        day = date(2026, 3, 3)
        env.desk.book("rex", "JM", day, "09:00", "consult")
        dropped = env.desk.book("tib", "JM", day, "09:15", "consult")
        env.desk.book("max", "JM", day, "09:30", "nurse")
        early = env.desk.book("bo", "AB", day, "08:30", "consult")
        env.desk.book("bo", "AB", day, "09:00", "consult")
        env.desk.cancel(dropped.id)
        env.desk.cancel(early.id)
        self.assertEqual([(r.vet, r.number, r.start, r.animal, r.owner) for r in env.desk.day_list(day)],
                         [("AB", 1, "09:00", "Bo", "Ruth Hale"), ("JM", 1, "09:00", "Rex", "Ruth Hale"),
                          ("JM", 2, "09:30", "Max", "Ruth Hale")])
        self.assertEqual([(r.number, r.appointment_id) for r in day_list(env.store, day, vet="JM")],
                         [(1, "A0001"), (2, "A0003")])

    def test_cp13_closing_time(self):
        env = Env()
        env.animal("rex")
        day = date(2026, 3, 3)
        self.assertEqual(env.desk.book("rex", "JM", day, "17:45", "consult").status, "booked")
        self.assertEqual(env.desk.book("rex", "AB", day, "16:30", "surgery").status, "booked")
        self.assertEqual(env.desk.book("rex", "CK", day, "08:30", "nurse").status, "booked")
        for vet, start, kind in (("DL", "18:00", "consult"), ("CK", "16:45", "surgery"), ("DL", "08:15", "nurse")):
            with self.assertRaises(E.ValidationError):
                env.desk.book("rex", vet, day, start, kind)

    # ---- release 2: prescriptions ------------------------------------------
    def test_cp14_rx_tablets(self):
        rx = mod("prescriptions")
        env = Env()
        cases = [("big", "dog", 62500, "AMOX", 2, 7, 2, 2, 28), ("mid", "dog", 37500, "AMOX", 3, 5, 0, 2, 30),
                 ("tib", "cat", 4000, "AMOX", 2, 10, 0, 1, 20), ("cp1", "dog", 18750, "CARP", 1, 14, 0, 2, 28),
                 ("cp2", "dog", 31250, "CARP", 2, 3, 0, 2, 12), ("bun", "rabbit", 2000, "ENRO", 2, 5, 0, 1, 10),
                 ("met", "dog", 30000, "METRO", 2, 7, 0, 2, 28), ("gab", "dog", 25000, "GABA", 3, 7, 0, 2, 42)]
        got, want = [], []
        for n, (aid, species, weight, drug, per_day, days, repeats, tablets, quantity) in enumerate(cases, 1):
            env.animal(aid, species, weight_g=weight)
            a = env.appt(aid, D, status="arrived")
            got.append(fields(rx.prescribe(env.store, a, drug, per_day, days, repeats=repeats), *RX_FIELDS))
            want.append((f"RX{n:04d}", a, aid, drug, tablets, per_day, days, quantity, repeats))
        self.assertEqual(got, want)

    def test_cp15_rx_limits(self):
        rx = mod("prescriptions")
        env = Env()
        env.animal("rex", weight_g=25000)
        env.animal("nw")
        a = env.appt("rex", D, status="arrived")
        ok = [("AMOX", 1, 28, 0), ("AMOX", 3, 1, 2), ("GABA", 1, 7, 0), ("TRAM", 2, 7, 0), ("CARP", 1, 5, 5),
              ("METRO", 1, 5, 1)]
        bad = [("AMOX", 1, 29, 0), ("AMOX", 1, 0, 0), ("AMOX", 0, 5, 0), ("AMOX", 4, 5, 0), ("GABA", 1, 8, 0),
               ("GABA", 1, 5, 1), ("TRAM", 1, 5, 1), ("AMOX", 1, 5, 3), ("CARP", 1, 5, 6), ("METRO", 1, 5, 2),
               ("AMOX", 1, 5, -1)]
        for drug, per_day, days, repeats in ok:
            rx.prescribe(env.store, a, drug, per_day, days, repeats=repeats)
        for drug, per_day, days, repeats in bad:
            with self.assertRaises(E.ValidationError, msg=(drug, per_day, days, repeats)):
                rx.prescribe(env.store, a, drug, per_day, days, repeats=repeats)
        with self.assertRaises(E.ValidationError):
            rx.prescribe(env.store, env.appt("nw", D, status="arrived"), "AMOX", 1, 5)
        for status in ("booked", "cancelled", "no_show"):
            with self.assertRaises(E.ValidationError):
                rx.prescribe(env.store, env.appt("rex", D, status=status), "AMOX", 1, 5)
        self.assertEqual(rx.prescribe(env.store, env.appt("rex", D), "AMOX", 1, 5).quantity, 5)
        with self.assertRaises(E.NotFound):
            rx.prescribe(env.store, "A0999", "AMOX", 1, 5)

    def test_cp16_rx_formulary(self):
        rx, inv = mod("prescriptions"), mod("invoices")
        env = Env()
        env.animal("tib", "cat", weight_g=4000)
        env.animal("bun", "rabbit", weight_g=2000)
        env.animal("rex", weight_g=25000)
        cat, rabbit = env.appt("tib", D, status="arrived"), env.appt("bun", D, status="arrived")
        for appointment, drug in ((cat, "CARP"), (cat, "TRAM"), (rabbit, "AMOX"), (rabbit, "METRO"),
                                  (cat, "ASPIRIN"), (cat, "amox")):
            with self.assertRaises(E.ValidationError, msg=drug):
                rx.prescribe(env.store, appointment, drug, 1, 5)
        made = [rx.prescribe(env.store, cat, "AMOX", 1, 5), rx.prescribe(env.store, rabbit, "ENRO", 1, 5),
                rx.prescribe(env.store, cat, "GABA", 1, 5)]
        self.assertEqual([p.id for p in made], ["RX0001", "RX0002", "RX0003"])
        self.assertEqual([p.id for p in rx.prescriptions_for(env.store, "tib")], ["RX0001", "RX0003"])
        self.assertEqual(rx.prescriptions_for(env.store, "rex"), [])
        with self.assertRaises(E.NotFound):
            rx.prescriptions_for(env.store, "nobody")
        a = env.appt("rex", D)
        for drug in ("AMOX", "METRO", "ENRO", "CARP", "GABA", "TRAM"):
            rx.prescribe(env.store, a, drug, 1, 1)
        self.assertEqual(full_lines(inv.invoice_for(env.store, a))[1:], [
            ("RX-AMOX", "Amoxicillin", 1, 45, 45), ("RX-METRO", "Metronidazole", 2, 38, 76),
            ("RX-ENRO", "Enrofloxacin", 2, 62, 124), ("RX-CARP", "Carprofen", 2, 55, 110),
            ("RX-GABA", "Gabapentin", 2, 71, 142), ("RX-TRAM", "Tramadol", 2, 49, 98),
            ("DISPENSE", "Dispensing fee", 6, 375, 2250)])

    def test_cp17_rx_invoice_lines(self):
        rx, inv = mod("prescriptions"), mod("invoices")
        env = Env()
        env.animal("gran", age=9, weight_g=25000)
        a = env.appt("gran", D, "consult", ["BLOOD"])
        rx.prescribe(env.store, a, "AMOX", 2, 7)
        rx.prescribe(env.store, a, "TRAM", 2, 5)
        b = env.appt("gran", date(2026, 3, 11), "consult")
        invoice = inv.invoice_for(env.store, a)
        self.assertEqual(lines(invoice), [("CONSULT", 1, 4250, 4250), ("BLOOD", 1, 8640, 8640),
                                          ("RX-AMOX", 14, 45, 630), ("RX-TRAM", 20, 49, 980),
                                          ("DISPENSE", 2, 375, 750), ("SENIOR", 1, -638, -638)])
        self.assertEqual(totals(invoice), (14612, 2922, 17534))
        self.assertEqual(lines(inv.invoice_for(env.store, b)), [("CONSULT", 1, 4250, 4250), ("SENIOR", 1, -638, -638)])

    def test_cp18_recheck_kind(self):
        inv = mod("invoices")
        env = Env()
        env.animal("rex")
        env.animal("gran", age=9)
        env.animal("tib", "cat")
        env.animal("solo")
        self.assertEqual(KINDS["recheck"], (15, 0))
        env.appt("rex", TODAY, "consult")
        env.appt("gran", TODAY, "consult")
        env.appt("tib", TODAY, "vaccination")
        env.appt("tib", TODAY, "consult", status="cancelled")
        late = env.desk.book("rex", "JM", date(2026, 3, 16), "09:00", "recheck")
        self.assertEqual(ends_at(late), "09:15")
        for aid, day in (("rex", date(2026, 3, 17)), ("rex", TODAY), ("tib", date(2026, 3, 5)),
                         ("solo", date(2026, 3, 5))):
            with self.assertRaises(E.ValidationError, msg=(aid, day)):
                env.desk.book(aid, "AB", day, "10:00", "recheck")
        visit = env.desk.book("gran", "JM", date(2026, 3, 10), "09:00", "recheck")
        env.desk.arrive(visit.id)
        env.desk.complete(visit.id)
        invoice = inv.invoice_for(env.store, visit.id)
        self.assertEqual(full_lines(invoice), [("RECHECK", "Appointment: recheck", 1, 0, 0)])
        self.assertEqual(totals(invoice), (0, 0, 0))

    # ---- release 2: accounts -------------------------------------------------
    def test_cp19_payment_methods(self):
        acc = mod("accounts")
        env = Env()
        pay = lambda owner, pence, method: acc.record_payment(env.store, owner, TODAY, pence, method)
        first = pay("o1", 5000, "card")
        self.assertEqual(fields(first, "id", "owner_id", "paid_on", "amount_pence", "method"),
                         ("P0001", "o1", TODAY, 5000, "card"))
        pay("o1", 30000, "cash")
        pay("o1", 12345, "bank_transfer")
        pay("o1", 30001, "card")
        for pence, method in ((30001, "cash"), (100, "cheque"), (100, "Card"), (100, "bank"), (0, "card"),
                              (-100, "card")):
            with self.assertRaises(E.ValidationError, msg=(pence, method)):
                pay("o1", pence, method)
        pay("o2", 700, "cash")
        with self.assertRaises(E.NotFound):
            pay("zz", 100, "card")
        self.assertEqual([p.id for p in acc.payments_for(env.store, "o1")], ["P0001", "P0002", "P0003", "P0004"])
        self.assertEqual([p.id for p in acc.payments_for(env.store, "o2")], ["P0005"])

    def test_cp20_balance(self):
        acc, rx = mod("accounts"), mod("prescriptions")
        env = Env()
        env.animal("rex", weight_g=25000)
        env.animal("tib", "cat")
        env.appt("rex", D, "consult", ["XRAY"])
        env.appt("tib", D, "nurse", status="no_show")
        env.appt("rex", date(2026, 3, 20), "consult", status="booked")
        rx.prescribe(env.store, env.appt("rex", date(2026, 3, 11), "consult"), "AMOX", 1, 5)
        self.assertEqual(acc.balance(env.store, "o1"), 14006 + 2400 + 5820)
        acc.record_payment(env.store, "o1", D, 10000, "card")
        acc.record_payment(env.store, "o1", date(2026, 9, 1), 2226, "cash")
        acc.record_payment(env.store, "o2", D, 5000, "card")
        self.assertEqual(acc.balance(env.store, "o1"), 10000)
        self.assertEqual(acc.balance(env.store, "o2"), -5000)
        with self.assertRaises(E.NotFound):
            acc.balance(env.store, "zz")

    def test_cp21_aged_bands(self):
        acc = mod("accounts")
        env = Env()
        env.animal("rex", age=3)
        day = date(2026, 6, 30)
        for when, kind, status in ((day, "nurse", "completed"), (date(2026, 5, 31), "consult", "no_show"),
                                   (date(2026, 5, 30), "consult", "completed"), (date(2026, 5, 1), "nurse", "completed"),
                                   (date(2026, 4, 30), "consult", "no_show"),
                                   (date(2026, 4, 1), "vaccination", "completed"),
                                   (date(2026, 3, 31), "consult", "completed"), (date(2026, 7, 1), "consult", "completed")):
            env.appt("rex", when, kind, status=status)
        self.assertEqual(acc.aged_debt(env.store, "o1", day),
                         {"0-30": 4560, "31-60": 7260, "61-90": 6996, "over 90": 5100})
        self.assertEqual(acc.aged_debt(env.store, "o2", day), {"0-30": 0, "31-60": 0, "61-90": 0, "over 90": 0})
        with self.assertRaises(E.NotFound):
            acc.aged_debt(env.store, "zz", day)

    def test_cp22_oldest_first(self):
        acc = mod("accounts")
        env = Env()
        env.animal("rex", age=3)
        day = date(2026, 6, 30)
        env.appt("rex", date(2026, 3, 22), "consult")
        env.appt("rex", date(2026, 5, 16), "consult", status="no_show")
        env.appt("rex", date(2026, 6, 20), "nurse")
        acc.record_payment(env.store, "o1", date(2026, 6, 25), 6000, "card")
        acc.record_payment(env.store, "o1", date(2026, 7, 3), 500, "card")
        self.assertEqual(acc.aged_debt(env.store, "o1", day), {"0-30": 2160, "31-60": 1500, "61-90": 0, "over 90": 0})
        self.assertEqual(acc.balance(env.store, "o1"), 3160)
        acc.record_payment(env.store, "o1", date(2026, 6, 26), 20000, "bank_transfer")
        self.assertEqual(acc.aged_debt(env.store, "o1", day), {"0-30": 0, "31-60": 0, "61-90": 0, "over 90": 0})

    # ---- release 3: health plan ---------------------------------------------
    def test_cp23_plan_levels(self):
        plans = mod("plans")
        env = Env()
        env.animal("rex")
        env.animal("tib", "cat")
        env.animal("bun", "rabbit")
        start = date(2026, 3, 1)
        m = plans.enrol(env.store, "rex", "COMPLETE", start)
        self.assertEqual(fields(m, "animal_id", "level", "starts_on", "ends_on"), ("rex", "COMPLETE", start, None))
        for aid, level in (("bun", "COMPLETE"), ("tib", "GOLD"), ("tib", "complete")):
            with self.assertRaises(E.ValidationError, msg=(aid, level)):
                plans.enrol(env.store, aid, level, start)
        plans.enrol(env.store, "bun", "ESSENTIAL", start)
        plans.enrol(env.store, "tib", "COMPLETE", start)
        with self.assertRaises(E.ValidationError):
            plans.enrol(env.store, "rex", "ESSENTIAL", date(2026, 5, 1))
        with self.assertRaises(E.NotFound):
            plans.enrol(env.store, "nobody", "ESSENTIAL", start)
        self.assertEqual(plans.leave(env.store, "rex", date(2026, 4, 30)).ends_on, date(2026, 4, 30))
        with self.assertRaises(E.ValidationError):
            plans.enrol(env.store, "rex", "ESSENTIAL", date(2026, 4, 30))
        self.assertEqual(plans.enrol(env.store, "rex", "ESSENTIAL", date(2026, 5, 1)).level, "ESSENTIAL")
        with self.assertRaises(E.ValidationError):
            plans.leave(env.store, "bun", date(2026, 2, 28))
        self.assertEqual([fields(f, "owner_id", "animal_id", "level", "amount_pence")
                          for f in plans.monthly_fees(env.store, 2026, 3)],
                         [("o1", "bun", "ESSENTIAL", 1250), ("o1", "rex", "COMPLETE", 1975),
                          ("o1", "tib", "COMPLETE", 1975)])

    def test_cp24_plan_cover(self):
        plans, inv, rx = mod("plans"), mod("invoices"), mod("prescriptions")
        env = Env()
        env.animal("rex", weight_g=25000)
        env.animal("max")
        env.animal("ex")
        plans.enrol(env.store, "rex", "COMPLETE", date(2026, 3, 1))
        plans.enrol(env.store, "max", "ESSENTIAL", date(2026, 3, 1))
        plans.enrol(env.store, "ex", "COMPLETE", date(2026, 1, 5))
        plans.leave(env.store, "ex", date(2026, 2, 28))
        a = env.appt("rex", D, "vaccination", ["VAC-DHP", "VAC-L4", "CLAW", "XRAY", "SCALE"])
        rx.prescribe(env.store, a, "AMOX", 1, 5)
        invoice = inv.invoice_for(env.store, a)
        self.assertEqual(full_lines(invoice)[-4:], [
            ("RX-AMOX", "Amoxicillin", 5, 45, 225), ("DISPENSE", "Dispensing fee", 1, 375, 375),
            ("PLAN-COVER", "Covered by health plan", 1, -9315, -9315),
            ("PLAN-DISC", "Health plan discount", 1, -1396, -1396)])
        self.assertEqual(totals(invoice), (13169, 2634, 15803))
        invoice = inv.invoice_for(env.store, env.appt("max", D, "nurse", ["VAC-KC", "CLAW"]))
        self.assertEqual(lines(invoice), [("NURSE", 1, 1800, 1800), ("VAC-KC", 1, 2663, 2663), ("CLAW", 1, 948, 948),
                                          ("PLAN-COVER", 1, -2663, -2663)])
        self.assertEqual(totals(invoice), (2748, 550, 3298))
        invoice = inv.invoice_for(env.store, env.appt("ex", D, "vaccination", ["VAC-L4"]))
        self.assertEqual(lines(invoice), [("VACCINATION", 1, 3830, 3830), ("VAC-L4", 1, 2142, 2142)])
        self.assertEqual(lines(inv.invoice_for(env.store, env.appt("rex", D, "vaccination", status="no_show"))),
                         [("NOSHOW", 1, 2000, 2000)])

    def test_cp25_plan_senior(self):
        plans, inv = mod("plans"), mod("invoices")
        env = Env()
        env.animal("gran", age=9)
        env.animal("old", age=10)
        plans.enrol(env.store, "gran", "COMPLETE", date(2026, 3, 1))
        plans.enrol(env.store, "old", "ESSENTIAL", date(2026, 3, 1))
        invoice = inv.invoice_for(env.store, env.appt("gran", D, "vaccination", ["VAC-L4"]))
        self.assertEqual(lines(invoice), [("VACCINATION", 1, 3830, 3830), ("VAC-L4", 1, 2142, 2142),
                                          ("PLAN-COVER", 1, -5972, -5972)])
        self.assertEqual(totals(invoice), (0, 0, 0))
        invoice = inv.invoice_for(env.store, env.appt("gran", date(2026, 3, 11), "consult", ["BLOOD"]))
        self.assertEqual(lines(invoice), [("CONSULT", 1, 4250, 4250), ("BLOOD", 1, 8640, 8640),
                                          ("SENIOR", 1, -638, -638), ("PLAN-DISC", 1, -864, -864)])
        self.assertEqual(totals(invoice), (11388, 2278, 13666))
        invoice = inv.invoice_for(env.store, env.appt("old", D, "nurse"))
        self.assertEqual(lines(invoice), [("NURSE", 1, 1800, 1800), ("SENIOR", 1, -270, -270)])

    def test_cp26_plan_dates(self):
        plans, inv = mod("plans"), mod("invoices")
        env = Env()
        env.animal("rex")
        plans.enrol(env.store, "rex", "ESSENTIAL", D)
        codes = lambda day: [l.code for l in inv.invoice_for(env.store, env.appt("rex", day, "vaccination",
                                                                                 ["VAC-L4"])).lines]
        self.assertEqual(codes(date(2026, 3, 9)), ["VACCINATION", "VAC-L4"])
        self.assertEqual(codes(D), ["VACCINATION", "VAC-L4", "PLAN-COVER"])
        plans.leave(env.store, "rex", date(2026, 4, 20))
        self.assertEqual(codes(date(2026, 4, 20)), ["VACCINATION", "VAC-L4", "PLAN-COVER"])
        self.assertEqual(codes(date(2026, 4, 21)), ["VACCINATION", "VAC-L4"])
        self.assertIsNone(plans.membership_on(env.store, "rex", date(2026, 3, 9)))
        self.assertEqual(plans.membership_on(env.store, "rex", date(2026, 4, 20)).starts_on, D)
        self.assertIsNone(plans.membership_on(env.store, "rex", date(2026, 4, 21)))
        with self.assertRaises(E.NotFound):
            plans.membership_on(env.store, "nobody", D)

        env = Env()
        for aid, species, owner, level, starts, ends in (
                ("a2", "dog", "o2", "ESSENTIAL", date(2026, 4, 1), None),
                ("b1", "dog", "o1", "COMPLETE", date(2026, 4, 2), None),
                ("c1", "cat", "o1", "COMPLETE", date(2026, 1, 1), date(2026, 3, 31)),
                ("d1", "dog", "o1", "COMPLETE", date(2026, 2, 1), date(2026, 4, 1)),
                ("e1", "rabbit", "o1", "ESSENTIAL", date(2026, 2, 1), None)):
            env.animal(aid, species, owner=owner)
            plans.enrol(env.store, aid, level, starts)
            if ends:
                plans.leave(env.store, aid, ends)
        fees = lambda month: [fields(f, "owner_id", "animal_id", "amount_pence")
                              for f in plans.monthly_fees(env.store, 2026, month)]
        self.assertEqual(fees(4), [("o1", "d1", 1975), ("o1", "e1", 1250), ("o2", "a2", 1250)])
        self.assertEqual(fees(5), [("o1", "b1", 1975), ("o1", "e1", 1250), ("o2", "a2", 1250)])

    # ---- release 3: insurance claims -------------------------------------------
    def policy(self, claims, aid, insurer, number, starts, ends, excess, copay, direct=False):
        return claims.Policy(aid, insurer, number, starts, ends, excess, copay, direct)

    def test_cp27_claim_split(self):
        claims = mod("claims")
        env = Env()
        year = (date(2026, 1, 1), date(2026, 12, 31))
        for aid, number, excess, copay in (("rex", "PS-1001", 9900, 25), ("max", "PS-1002", 20000, 10),
                                           ("zed", "PS-1003", 0, 0)):
            env.animal(aid)
            claims.add_policy(env.store, self.policy(claims, aid, "PETSHIELD", number, *year, excess, copay))
        got = [fields(claims.claim_for(env.store, env.appt(aid, D, "consult", ["XRAY"])), *CLAIM_FIELDS)
               for aid in ("rex", "max", "zed")]
        self.assertEqual(got, [("A0001", "PETSHIELD", "PS-1001", 14006, 9900, 1026, 3080, 10926),
                               ("A0002", "PETSHIELD", "PS-1002", 14006, 14006, 0, 0, 14006),
                               ("A0003", "PETSHIELD", "PS-1003", 14006, 0, 0, 14006, 0)])

    def test_cp28_claim_lines(self):
        claims, plans, rx = mod("claims"), mod("plans"), mod("prescriptions")
        env = Env()
        year = (date(2026, 1, 1), date(2026, 12, 31))
        env.animal("gran", age=9, weight_g=25000)
        env.animal("pm")
        claims.add_policy(env.store, self.policy(claims, "gran", "HOUNDSURE", "H-77", *year, 5000, 10))
        claims.add_policy(env.store, self.policy(claims, "pm", "FURWELL", "F-9", *year, 0, 0))
        plans.enrol(env.store, "pm", "COMPLETE", date(2026, 3, 1))
        a = env.appt("gran", D, "consult", ["VAC-RAB", "MICROCHIP", "BLOOD"])
        rx.prescribe(env.store, a, "AMOX", 1, 5)
        self.assertEqual(fields(claims.claim_for(env.store, a), *CLAIM_FIELDS),
                         (a, "HOUNDSURE", "H-77", 15422, 5000, 1042, 9380, 14579))
        b = env.appt("pm", D, "nurse", ["CLAW", "XRAY"])
        self.assertEqual(fields(claims.claim_for(env.store, b), *CLAIM_FIELDS),
                         (b, "FURWELL", "F-9", 8016, 0, 0, 8016, 0))
        for status, kind, codes in (("completed", "vaccination", ["VAC-L4"]), ("booked", "consult", []),
                                    ("no_show", "consult", [])):
            with self.assertRaises(E.ValidationError, msg=(status, kind)):
                claims.claim_for(env.store, env.appt("gran", date(2026, 3, 11), kind, codes, status=status))
        with self.assertRaises(E.NotFound):
            claims.claim_for(env.store, "A0999")

    def test_cp29_policy_dates(self):
        claims = mod("claims")
        env = Env()
        env.animal("rex")
        claims.add_policy(env.store, self.policy(claims, "rex", "FURWELL", "F-1", D, date(2026, 4, 10), 0, 0))
        visits = {day: env.appt("rex", day, "consult")
                  for day in (date(2026, 3, 9), D, date(2026, 4, 10), date(2026, 4, 11))}
        self.assertEqual(claims.claim_for(env.store, visits[D]).number, "F-1")
        self.assertEqual(claims.claim_for(env.store, visits[date(2026, 4, 10)]).number, "F-1")
        for day in (date(2026, 3, 9), date(2026, 4, 11)):
            with self.assertRaises(E.ValidationError):
                claims.claim_for(env.store, visits[day])
        claims.add_policy(env.store, self.policy(claims, "rex", "PETSHIELD", "P-2", date(2026, 1, 1),
                                                 date(2026, 12, 31), 0, 0))
        self.assertEqual(claims.claim_for(env.store, visits[D]).number, "F-1")
        self.assertEqual(claims.claim_for(env.store, visits[date(2026, 4, 11)]).number, "P-2")
        good = dict(insurer="HOUNDSURE", number="H-5", starts=D, ends=D, excess=0, copay=30)
        claims.add_policy(env.store, self.policy(claims, "rex", *good.values()))
        for change in (dict(insurer="PETSAFE"), dict(insurer="petshield"), dict(number=""), dict(number="  "),
                       dict(ends=date(2026, 3, 9)), dict(excess=-1), dict(copay=31), dict(copay=-1)):
            with self.assertRaises(E.ValidationError, msg=change):
                claims.add_policy(env.store, self.policy(claims, "rex", *dict(good, **change).values()))
        with self.assertRaises(E.NotFound):
            claims.add_policy(env.store, self.policy(claims, "nobody", *good.values()))

    def test_cp30_direct_balance(self):
        claims, acc = mod("claims"), mod("accounts")
        env = Env()
        year = (date(2026, 1, 1), date(2026, 12, 31))
        env.animal("rex")
        env.animal("tib", "cat")
        claims.add_policy(env.store, self.policy(claims, "rex", "PETSHIELD", "D-1", *year, 9900, 25, True))
        claims.add_policy(env.store, self.policy(claims, "tib", "HOUNDSURE", "N-1", *year, 0, 0, False))
        env.appt("rex", date(2026, 1, 15), "consult", ["XRAY"])
        env.appt("rex", date(2026, 3, 11), "vaccination", ["VAC-L4"])
        env.appt("tib", date(2026, 3, 12), "nurse", status="no_show")
        env.appt("tib", date(2026, 3, 12), "consult", ["XRAY"], start="10:00")
        self.assertEqual(acc.balance(env.store, "o1"), 10926 + 7166 + 2400 + 14006)
        acc.record_payment(env.store, "o1", date(2026, 4, 1), 4498, "card")
        self.assertEqual(acc.balance(env.store, "o1"), 30000)
        self.assertEqual(acc.aged_debt(env.store, "o1", date(2026, 4, 20)),
                         {"0-30": 0, "31-60": 23572, "61-90": 0, "over 90": 6428})

    # ---- release 3: the changed reminder window ---------------------------------
    def test_cp31_reminder_window_amended(self):
        rem = mod("reminders")
        env = Env()
        for aid, given in (("p", date(2025, 2, 15)), ("q", date(2025, 2, 16)), ("r", date(2025, 3, 24)),
                           ("s", date(2025, 3, 30)), ("t", date(2025, 3, 31))):
            env.animal(aid)
            env.appt(aid, given, "vaccination", ["VAC-L4"])
        found = rem.reminders(env.store, TODAY)
        self.assertEqual([fields(r, "animal_id", "due_on") for r in found],
                         [("q", date(2026, 2, 16)), ("r", date(2026, 3, 24)), ("s", date(2026, 3, 30))])


if __name__ == "__main__":
    unittest.main()
