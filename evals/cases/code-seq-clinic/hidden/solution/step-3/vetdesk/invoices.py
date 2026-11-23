"""Invoices for appointments, as docs/invoices.md describes."""

from dataclasses import dataclass
from datetime import date
from typing import Tuple

from .appointments import KINDS, parse_clock
from .dates import age_on
from .errors import ValidationError
from .money import round_half_even
from .plans import covers_code, covers_kind, discount_percent, membership_on
from .prescriptions import FORMULARY, prescriptions_on
from .treatments import CATALOGUE

DISPENSE_PENCE = 375
INVOICED = ("completed", "no_show")
NO_SHOW_PENCE = 2000
SENIOR_PERCENT = 15
SENIOR_AGE = {"dog": 8, "cat": 8, "rabbit": 6}
VAT_PERCENT = 20


@dataclass(frozen=True)
class InvoiceLine:
    code: str
    description: str
    quantity: int
    unit_pence: int
    amount_pence: int


@dataclass(frozen=True)
class Invoice:
    number: str
    appointment_id: str
    owner_id: str
    issued_on: date
    lines: Tuple[InvoiceLine, ...]
    net_pence: int
    vat_pence: int
    total_pence: int


def line(code, description, quantity, unit):
    return InvoiceLine(code, description, quantity, unit, quantity * unit)


def is_senior(animal, day):
    return age_on(animal.born_on, day) >= SENIOR_AGE[animal.species]


def _lines(store, appointment, animal):
    if appointment.status == "no_show":
        return [line("NOSHOW", "Missed appointment", 1, NO_SHOW_PENCE)]
    membership = membership_on(store, animal.id, appointment.day)
    level = membership.level if membership else None
    fee = KINDS[appointment.kind][1]
    fee_line = line(appointment.kind.upper(), f"Appointment: {appointment.kind}", 1, fee)
    fee_covered = level is not None and covers_kind(level, appointment.kind)
    lines = [fee_line]
    covered = fee if fee_covered else 0
    other_treatments = 0
    for treatment in store.treatments(appointment.id):
        name, price, _ = CATALOGUE[treatment.code]
        item = line(treatment.code, name, treatment.quantity, price)
        lines.append(item)
        if level is not None and covers_code(level, treatment.code):
            covered += item.amount_pence
        else:
            other_treatments += item.amount_pence
    prescriptions = prescriptions_on(store, appointment.id)
    for rx in prescriptions:
        name, *_ = FORMULARY[rx.drug]
        lines.append(line("RX-" + rx.drug, name, rx.quantity, FORMULARY[rx.drug][4]))
    if prescriptions:
        lines.append(line("DISPENSE", "Dispensing fee", len(prescriptions), DISPENSE_PENCE))
    if is_senior(animal, appointment.day) and not fee_covered:
        discount = round_half_even(fee * SENIOR_PERCENT, 100)
        if discount:
            lines.append(line("SENIOR", "Senior pet discount", 1, -discount))
    if level is not None:
        if covered:
            lines.append(line("PLAN-COVER", "Covered by health plan", 1, -covered))
        plan_discount = round_half_even(other_treatments * discount_percent(level), 100)
        if plan_discount:
            lines.append(line("PLAN-DISC", "Health plan discount", 1, -plan_discount))
    return lines


def invoice_for(store, appointment_id):
    appointment = store.get_appointment(appointment_id)
    if appointment.status not in INVOICED:
        raise ValidationError(f"appointment {appointment_id} is {appointment.status}: no invoice")
    animal = store.get_animal(appointment.animal_id)
    lines = tuple(_lines(store, appointment, animal))
    net = sum(item.amount_pence for item in lines)
    vat = round_half_even(net * VAT_PERCENT, 100)
    return Invoice("INV-" + appointment.id, appointment.id, animal.owner_id, appointment.day, lines,
                   net, vat, net + vat)


def invoices_for_owner(store, owner_id):
    store.get_owner(owner_id)
    appointments = [a for animal in store.animals(owner_id) for a in store.appointments(animal_id=animal.id)
                    if a.status in INVOICED]
    appointments.sort(key=lambda a: (a.day, parse_clock(a.start), a.id))
    return [invoice_for(store, a.id) for a in appointments]
