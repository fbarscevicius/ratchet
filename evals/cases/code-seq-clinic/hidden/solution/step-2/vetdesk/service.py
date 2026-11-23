"""ClinicDesk: the operations the reception desk uses."""

import re
from dataclasses import replace

from .appointments import (BOOK_AHEAD_DAYS, CLOSES, KINDS, OPENS, RECHECK_WITHIN_DAYS, STEP_MINUTES, day_list,
                           duration, parse_clock)
from .errors import ValidationError
from .models import SPECIES, Appointment, TreatmentLine
from .treatments import lookup

VET_CODE = re.compile(r"[A-Z]{2,3}")


def _blank(value):
    return not isinstance(value, str) or not value.strip()


class ClinicDesk:
    """Owners, animals, appointments and treatments over one store."""

    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    # owners and animals
    def add_owner(self, owner):
        if _blank(owner.id):
            raise ValidationError("owner id is empty")
        if _blank(owner.name):
            raise ValidationError("owner name is empty")
        return self.store.add_owner(owner)

    def register(self, animal):
        if _blank(animal.id):
            raise ValidationError("animal id is empty")
        if _blank(animal.name):
            raise ValidationError("animal name is empty")
        if animal.species not in SPECIES:
            raise ValidationError(f"unknown species: {animal.species!r}")
        self.store.get_owner(animal.owner_id)
        if animal.born_on > self.clock.today():
            raise ValidationError("born in the future")
        self._check_weight(animal.weight_g)
        return self.store.add_animal(animal)

    def set_weight(self, animal_id, weight_g):
        animal = self.store.get_animal(animal_id)
        self._check_weight(weight_g)
        return self.store.update_animal(replace(animal, weight_g=weight_g))

    @staticmethod
    def _check_weight(weight_g):
        if weight_g is None:
            return
        if isinstance(weight_g, bool) or not isinstance(weight_g, int) or weight_g <= 0:
            raise ValidationError(f"bad weight: {weight_g!r}")

    # appointments
    def book(self, animal_id, vet, day, start, kind):
        self.store.get_animal(animal_id)
        if not isinstance(vet, str) or not VET_CODE.fullmatch(vet):
            raise ValidationError(f"bad vet code: {vet!r}")
        if kind not in KINDS:
            raise ValidationError(f"unknown appointment kind: {kind!r}")
        begin = parse_clock(start)
        if begin % STEP_MINUTES:
            raise ValidationError(f"{start} is not on a {STEP_MINUTES}-minute step")
        end = begin + duration(kind)
        if begin < OPENS or end > CLOSES:
            raise ValidationError(f"{start} {kind} is outside opening hours")
        today = self.clock.today()
        if day < today:
            raise ValidationError(f"{day} is in the past")
        if (day - today).days > BOOK_AHEAD_DAYS:
            raise ValidationError(f"{day} is more than {BOOK_AHEAD_DAYS} days ahead")
        if day.weekday() == 6:
            raise ValidationError("the surgery is closed on Sundays")
        for other in self.store.appointments(day=day):
            if other.vet != vet or other.status == "cancelled":
                continue
            other_begin = parse_clock(other.start)
            if begin < other_begin + duration(other.kind) and other_begin < end:
                raise ValidationError(f"{vet} is busy at {start} on {day}")
        if kind == "recheck" and not any(
                a.kind == "consult" and a.status == "completed"
                and 1 <= (day - a.day).days <= RECHECK_WITHIN_DAYS
                for a in self.store.appointments(animal_id=animal_id)):
            raise ValidationError("a recheck needs a completed consult in the 14 days before")
        appointment_id = f"A{len(self.store.appointments()) + 1:04d}"
        return self.store.add_appointment(Appointment(appointment_id, animal_id, vet, day, start, kind))

    def _move(self, appointment_id, allowed, status):
        appointment = self.store.get_appointment(appointment_id)
        if appointment.status not in allowed:
            raise ValidationError(f"cannot set {status} on an appointment that is {appointment.status}")
        return self.store.update_appointment(replace(appointment, status=status))

    def arrive(self, appointment_id):
        return self._move(appointment_id, ("booked",), "arrived")

    def complete(self, appointment_id):
        return self._move(appointment_id, ("arrived",), "completed")

    def cancel(self, appointment_id):
        return self._move(appointment_id, ("booked",), "cancelled")

    def no_show(self, appointment_id):
        return self._move(appointment_id, ("booked",), "no_show")

    # treatments
    def record_treatment(self, appointment_id, code, quantity=1):
        appointment = self.store.get_appointment(appointment_id)
        if appointment.status not in ("arrived", "completed"):
            raise ValidationError(f"appointment {appointment_id} is {appointment.status}")
        _, _, species = lookup(code)
        animal = self.store.get_animal(appointment.animal_id)
        if animal.species not in species:
            raise ValidationError(f"{code} is not given to a {animal.species}")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            raise ValidationError(f"bad quantity: {quantity!r}")
        return self.store.add_treatment(TreatmentLine(appointment_id, code, quantity))

    def treatments(self, appointment_id):
        self.store.get_appointment(appointment_id)
        return self.store.treatments(appointment_id)

    def day_list(self, day, vet=None):
        return day_list(self.store, day, vet)
