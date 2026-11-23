"""Visible tests. They show how the package is used and cover little."""

import unittest
from datetime import date

from vetdesk import (
    Animal,
    ClinicDesk,
    FixedClock,
    InMemoryStore,
    NotFound,
    Owner,
    ValidationError,
    age_on,
    format_pence,
    round_half_even,
)

TODAY = date(2026, 3, 2)


def make_desk():
    desk = ClinicDesk(InMemoryStore(), FixedClock(TODAY))
    desk.add_owner(Owner("o1", "Ruth Hale", "01632 960001"))
    desk.register(Animal("rex", "Rex", "dog", date(2019, 5, 4), "o1", 24000))
    desk.register(Animal("tib", "Tibbles", "cat", date(2021, 9, 12), "o1"))
    return desk


class MoneyAndAgeTests(unittest.TestCase):
    def test_money(self):
        self.assertEqual(format_pence(123456), "1,234.56")
        self.assertEqual(round_half_even(6375, 10), 638)
        self.assertEqual(round_half_even(14625, 10), 1462)

    def test_age(self):
        self.assertEqual(age_on(date(2018, 3, 10), date(2026, 3, 10)), 8)
        self.assertEqual(age_on(date(2018, 3, 10), date(2026, 3, 9)), 7)


class DeskTests(unittest.TestCase):
    def test_register(self):
        desk = make_desk()
        with self.assertRaises(ValidationError):
            desk.register(Animal("fin", "Fin", "fish", date(2024, 1, 1), "o1"))
        with self.assertRaises(NotFound):
            desk.register(Animal("bo", "Bo", "dog", date(2024, 1, 1), "nobody"))
        self.assertEqual(desk.set_weight("tib", 4100).weight_g, 4100)

    def test_booking_and_day_list(self):
        desk = make_desk()
        first = desk.book("rex", "JM", TODAY, "09:00", "consult")
        self.assertEqual((first.id, first.status), ("A0001", "booked"))
        with self.assertRaises(ValidationError):
            desk.book("tib", "JM", TODAY, "09:00", "consult")
        desk.book("tib", "JM", TODAY, "09:15", "vaccination")
        desk.book("tib", "AB", TODAY, "09:00", "nurse")
        rows = desk.day_list(TODAY)
        self.assertEqual([(r.vet, r.number, r.start, r.end, r.animal) for r in rows],
                         [("AB", 1, "09:00", "09:15", "Tibbles"),
                          ("JM", 1, "09:00", "09:15", "Rex"),
                          ("JM", 2, "09:15", "09:30", "Tibbles")])

    def test_status_and_treatments(self):
        desk = make_desk()
        appointment = desk.book("rex", "JM", TODAY, "10:00", "consult")
        with self.assertRaises(ValidationError):
            desk.record_treatment(appointment.id, "BLOOD")
        desk.arrive(appointment.id)
        desk.record_treatment(appointment.id, "BLOOD")
        desk.record_treatment(appointment.id, "XRAY", 2)
        with self.assertRaises(ValidationError):
            desk.record_treatment(appointment.id, "VAC-FLU")
        self.assertEqual(desk.complete(appointment.id).status, "completed")
        self.assertEqual([(t.code, t.quantity) for t in desk.treatments(appointment.id)],
                         [("BLOOD", 1), ("XRAY", 2)])
        with self.assertRaises(ValidationError):
            desk.cancel(appointment.id)


if __name__ == "__main__":
    unittest.main()
