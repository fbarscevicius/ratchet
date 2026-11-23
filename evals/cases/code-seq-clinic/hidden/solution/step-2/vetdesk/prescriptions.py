"""Prescriptions dosed by weight, as docs/prescriptions.md describes."""

from dataclasses import dataclass

from .errors import ValidationError
from .money import round_half_even

# code: (name, species, strength mg, dose mg per kg, price per tablet, controlled, most repeats)
FORMULARY = {
    "AMOX": ("Amoxicillin", ("dog", "cat"), 250, 10, 45, False, 2),
    "METRO": ("Metronidazole", ("dog", "cat"), 200, 15, 38, False, 1),
    "ENRO": ("Enrofloxacin", ("dog", "cat", "rabbit"), 50, 5, 62, False, 2),
    "CARP": ("Carprofen", ("dog",), 50, 4, 55, False, 5),
    "GABA": ("Gabapentin", ("dog", "cat"), 100, 10, 71, True, 0),
    "TRAM": ("Tramadol", ("dog",), 50, 4, 49, True, 0),
}
MAX_DAYS = 28
MAX_CONTROLLED_DAYS = 7
DOSES_PER_DAY = (1, 2, 3)


@dataclass(frozen=True)
class Prescription:
    id: str
    appointment_id: str
    animal_id: str
    drug: str
    tablets_per_dose: int
    doses_per_day: int
    days: int
    quantity: int
    repeats: int


def _whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def prescribe(store, appointment_id, drug, doses_per_day, days, repeats=0):
    appointment = store.get_appointment(appointment_id)
    if appointment.status not in ("arrived", "completed"):
        raise ValidationError(f"appointment {appointment_id} is {appointment.status}")
    if drug not in FORMULARY:
        raise ValidationError(f"not in the formulary: {drug!r}")
    _, species, strength, dose, _, controlled, most_repeats = FORMULARY[drug]
    animal = store.get_animal(appointment.animal_id)
    if animal.species not in species:
        raise ValidationError(f"{drug} is not given to a {animal.species}")
    if animal.weight_g is None:
        raise ValidationError(f"{animal.id} has no recorded weight")
    if not _whole(doses_per_day) or doses_per_day not in DOSES_PER_DAY:
        raise ValidationError(f"bad doses per day: {doses_per_day!r}")
    longest = MAX_CONTROLLED_DAYS if controlled else MAX_DAYS
    if not _whole(days) or not 1 <= days <= longest:
        raise ValidationError(f"bad number of days: {days!r}")
    if not _whole(repeats) or not 0 <= repeats <= most_repeats:
        raise ValidationError(f"bad number of repeats: {repeats!r}")
    tablets = max(1, round_half_even(animal.weight_g * dose, 1000 * strength))
    number = f"RX{len(store.prescriptions()) + 1:04d}"
    return store.add_prescription(Prescription(number, appointment.id, animal.id, drug, tablets, doses_per_day,
                                               days, tablets * doses_per_day * days, repeats))


def prescriptions_for(store, animal_id):
    store.get_animal(animal_id)
    return [p for p in store.prescriptions() if p.animal_id == animal_id]


def prescriptions_on(store, appointment_id):
    return [p for p in store.prescriptions() if p.appointment_id == appointment_id]
