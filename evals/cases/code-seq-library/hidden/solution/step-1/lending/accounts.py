"""Member accounts: charges, payments and the borrowing block."""

from dataclasses import dataclass
from datetime import date
from typing import Optional

from .errors import ValidationError

BLOCK_PENCE = 1000


@dataclass(frozen=True)
class AccountLine:
    id: str
    member_id: str
    day: date
    kind: str
    amount_pence: int
    barcode: Optional[str] = None


def post(store, member_id, day, kind, amount_pence, barcode=None):
    line = AccountLine(f"A{len(store.lines()) + 1}", member_id, day, kind, amount_pence, barcode)
    return store.add_line(line)


def statement(store, member_id):
    store.get_member(member_id)
    return store.lines(member_id=member_id)


def balance(store, member_id):
    return sum(line.amount_pence for line in statement(store, member_id))


def is_blocked(store, member_id):
    return balance(store, member_id) >= BLOCK_PENCE


def pay(library, member_id, amount_pence):
    owed = balance(library.store, member_id)
    if isinstance(amount_pence, bool) or not isinstance(amount_pence, int) or amount_pence <= 0:
        raise ValidationError(f"bad amount: {amount_pence!r}")
    if amount_pence > owed:
        raise ValidationError(f"{member_id} owes {owed}")
    return post(library.store, member_id, library.clock.today(), "payment", -amount_pence)
