"""Payments, balances and aged debt, as docs/accounts.md describes."""

from dataclasses import dataclass
from datetime import date

from .claims import direct_claim
from .errors import ValidationError
from .invoices import invoices_for_owner

METHODS = ("card", "cash", "bank_transfer")
CASH_LIMIT_PENCE = 30000
BANDS = (("0-30", 30), ("31-60", 60), ("61-90", 90), ("over 90", None))


@dataclass(frozen=True)
class Payment:
    id: str
    owner_id: str
    paid_on: date
    amount_pence: int
    method: str


def record_payment(store, owner_id, paid_on, amount_pence, method):
    store.get_owner(owner_id)
    if method not in METHODS:
        raise ValidationError(f"unknown payment method: {method!r}")
    if isinstance(amount_pence, bool) or not isinstance(amount_pence, int) or amount_pence <= 0:
        raise ValidationError(f"bad amount: {amount_pence!r}")
    if method == "cash" and amount_pence > CASH_LIMIT_PENCE:
        raise ValidationError("cash payments above 300.00 are not accepted")
    number = f"P{len(store.payments()) + 1:04d}"
    return store.add_payment(Payment(number, owner_id, paid_on, amount_pence, method))


def payments_for(store, owner_id):
    store.get_owner(owner_id)
    return [p for p in store.payments() if p.owner_id == owner_id]


def owed(store, invoice):
    """What the owner owes on one invoice: the owner's share when the insurer pays the surgery directly."""
    claim = direct_claim(store, invoice.appointment_id)
    return invoice.total_pence if claim is None else claim.owner_pays_pence


def balance(store, owner_id):
    invoices = invoices_for_owner(store, owner_id)
    return sum(owed(store, i) for i in invoices) - sum(p.amount_pence for p in payments_for(store, owner_id))


def _band(age):
    for name, upper in BANDS:
        if upper is None or age <= upper:
            return name


def aged_debt(store, owner_id, day):
    invoices = [i for i in invoices_for_owner(store, owner_id) if i.issued_on <= day]
    paid = sum(p.amount_pence for p in payments_for(store, owner_id) if p.paid_on <= day)
    bands = {name: 0 for name, _ in BANDS}
    for invoice in invoices:
        due = owed(store, invoice)
        covered = min(paid, due)
        paid -= covered
        bands[_band((day - invoice.issued_on).days)] += due - covered
    return bands
