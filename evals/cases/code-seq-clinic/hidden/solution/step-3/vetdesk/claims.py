"""Insurance claims, as docs/claims.md describes."""

from dataclasses import dataclass
from datetime import date

from .errors import ValidationError
from .invoices import VAT_PERCENT, invoice_for
from .money import round_half_even

INSURERS = ("PETSHIELD", "HOUNDSURE", "FURWELL")
ROUTINE = ("VACCINATION", "NURSE", "RECHECK", "CLAW", "MICROCHIP", "PLAN-COVER")
MAX_COPAY_PERCENT = 30


@dataclass(frozen=True)
class Policy:
    animal_id: str
    insurer: str
    number: str
    starts_on: date
    ends_on: date
    excess_pence: int
    copay_percent: int
    direct: bool = False


@dataclass(frozen=True)
class Claim:
    appointment_id: str
    insurer: str
    number: str
    claimed_pence: int
    excess_pence: int
    copay_pence: int
    insurer_pays_pence: int
    owner_pays_pence: int


def _whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def add_policy(store, policy):
    store.get_animal(policy.animal_id)
    if policy.insurer not in INSURERS:
        raise ValidationError(f"unknown insurer: {policy.insurer!r}")
    if not isinstance(policy.number, str) or not policy.number.strip():
        raise ValidationError("policy number is empty")
    if policy.ends_on < policy.starts_on:
        raise ValidationError("cover ends before it starts")
    if not _whole(policy.excess_pence) or policy.excess_pence < 0:
        raise ValidationError(f"bad excess: {policy.excess_pence!r}")
    if not _whole(policy.copay_percent) or not 0 <= policy.copay_percent <= MAX_COPAY_PERCENT:
        raise ValidationError(f"bad co-payment: {policy.copay_percent!r}")
    return store.add_policy(policy)


def policy_for(store, appointment):
    return next((p for p in store.policies(appointment.animal_id)
                 if p.starts_on <= appointment.day <= p.ends_on), None)


def _routine(code):
    return code in ROUTINE or code.startswith("VAC-")


def claim_for(store, appointment_id):
    appointment = store.get_appointment(appointment_id)
    if appointment.status != "completed":
        raise ValidationError(f"appointment {appointment_id} is {appointment.status}")
    policy = policy_for(store, appointment)
    if policy is None:
        raise ValidationError(f"no policy covers appointment {appointment_id}")
    invoice = invoice_for(store, appointment_id)
    net = sum(item.amount_pence for item in invoice.lines if not _routine(item.code))
    if net <= 0:
        raise ValidationError(f"nothing to claim on appointment {appointment_id}")
    claimed = net + round_half_even(net * VAT_PERCENT, 100)
    excess = min(policy.excess_pence, claimed)
    copay = round_half_even((claimed - excess) * policy.copay_percent, 100)
    insurer = claimed - excess - copay
    return Claim(appointment_id, policy.insurer, policy.number, claimed, excess, copay, insurer,
                 invoice.total_pence - insurer)


def direct_claim(store, appointment_id):
    """The claim when the insurer pays the surgery directly, else None."""
    appointment = store.get_appointment(appointment_id)
    policy = policy_for(store, appointment)
    if policy is None or not policy.direct:
        return None
    try:
        return claim_for(store, appointment_id)
    except ValidationError:
        return None
