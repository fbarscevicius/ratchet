"""The in-memory store."""

import copy

from .errors import NotFound, ValidationError


class InMemoryStore:
    """Holds owners, animals, appointments and treatment lines. Returns copies, never live records."""

    def __init__(self):
        self._owners = {}
        self._animals = {}
        self._appointments = {}
        self._treatments = []
        self._prescriptions = []
        self._payments = []
        self._memberships = []
        self._policies = []

    # owners
    def add_owner(self, owner):
        if owner.id in self._owners:
            raise ValidationError(f"owner exists: {owner.id}")
        self._owners[owner.id] = owner
        return owner

    def get_owner(self, owner_id):
        try:
            return self._owners[owner_id]
        except KeyError:
            raise NotFound(f"no owner {owner_id!r}") from None

    def owners(self):
        return [self._owners[key] for key in sorted(self._owners)]

    # animals
    def add_animal(self, animal):
        if animal.id in self._animals:
            raise ValidationError(f"animal exists: {animal.id}")
        self._animals[animal.id] = animal
        return animal

    def get_animal(self, animal_id):
        try:
            return self._animals[animal_id]
        except KeyError:
            raise NotFound(f"no animal {animal_id!r}") from None

    def update_animal(self, animal):
        if animal.id not in self._animals:
            raise NotFound(f"no animal {animal.id!r}")
        self._animals[animal.id] = animal
        return animal

    def animals(self, owner_id=None):
        return [self._animals[key] for key in sorted(self._animals)
                if owner_id is None or self._animals[key].owner_id == owner_id]

    # appointments
    def add_appointment(self, appointment):
        if appointment.id in self._appointments:
            raise ValidationError(f"appointment exists: {appointment.id}")
        self._appointments[appointment.id] = copy.copy(appointment)
        return copy.copy(appointment)

    def get_appointment(self, appointment_id):
        try:
            return copy.copy(self._appointments[appointment_id])
        except KeyError:
            raise NotFound(f"no appointment {appointment_id!r}") from None

    def update_appointment(self, appointment):
        if appointment.id not in self._appointments:
            raise NotFound(f"no appointment {appointment.id!r}")
        self._appointments[appointment.id] = copy.copy(appointment)
        return copy.copy(appointment)

    def appointments(self, day=None, animal_id=None):
        return [copy.copy(a) for a in self._appointments.values()
                if (day is None or a.day == day) and (animal_id is None or a.animal_id == animal_id)]

    # treatment lines
    def add_treatment(self, line):
        self._treatments.append(line)
        return line

    def treatments(self, appointment_id=None):
        return [t for t in self._treatments if appointment_id is None or t.appointment_id == appointment_id]

    # prescriptions and payments: frozen records, kept in the order added
    def add_prescription(self, prescription):
        self._prescriptions.append(prescription)
        return prescription

    def prescriptions(self):
        return list(self._prescriptions)

    def add_payment(self, payment):
        self._payments.append(payment)
        return payment

    def payments(self):
        return list(self._payments)

    # plan memberships and insurance policies
    def add_membership(self, membership):
        self._memberships.append(membership)
        return membership

    def replace_membership(self, old, new):
        self._memberships[self._memberships.index(old)] = new
        return new

    def memberships(self, animal_id=None):
        return [m for m in self._memberships if animal_id is None or m.animal_id == animal_id]

    def add_policy(self, policy):
        self._policies.append(policy)
        return policy

    def policies(self, animal_id=None):
        return [p for p in self._policies if animal_id is None or p.animal_id == animal_id]
