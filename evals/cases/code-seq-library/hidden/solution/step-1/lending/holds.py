"""Holds on items that are out on loan."""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Optional

from .errors import ValidationError
from .members import member_category

PICKUP_DAYS = 7
HOLD_LIMITS = {"junior": 3, "adult": 6, "senior": 6}
ACTIVE = ("waiting", "ready")


@dataclass
class Hold:
    id: str
    barcode: str
    member_id: str
    placed_on: date
    status: str = "waiting"
    ready_on: Optional[date] = None
    expires_on: Optional[date] = None


def _number(hold):
    return int(hold.id[1:])


def get_hold(store, hold_id):
    return store.get_hold(hold_id)


def queue(store, barcode):
    store.get_item(barcode)
    waiting = [h for h in store.holds(barcode=barcode) if h.status == "waiting"]
    return sorted(waiting, key=lambda h: (h.placed_on, _number(h)))


def hold_with_status(store, barcode, status):
    for hold in store.holds(barcode=barcode):
        if hold.status == status:
            return hold
    return None


def place_hold(library, member_id, barcode):
    store = library.store
    member = store.get_member(member_id)
    store.get_item(barcode)
    today = library.clock.today()
    item_holds = store.holds(barcode=barcode)
    loan = library.open_loan(barcode)
    if loan is None and not any(h.status in ACTIVE for h in item_holds):
        raise ValidationError(f"{barcode} is on the shelf")
    if loan is not None and loan.member_id == member_id:
        raise ValidationError(f"{member_id} has {barcode} on loan")
    if any(h.member_id == member_id and h.status in ACTIVE for h in item_holds):
        raise ValidationError(f"{member_id} already holds {barcode}")
    limit = HOLD_LIMITS[member_category(member, today)]
    if sum(h.status in ACTIVE for h in store.holds(member_id=member_id)) >= limit:
        raise ValidationError(f"{member_id} has {limit} active holds")
    return store.add_hold(Hold(f"H{len(store.holds()) + 1}", barcode, member_id, today))


def make_next_ready(library, barcode):
    """Make the first hold in the item's queue ready; return it, or None."""
    waiting = queue(library.store, barcode)
    if not waiting:
        return None
    today = library.clock.today()
    return library.store.update_hold(replace(waiting[0], status="ready", ready_on=today,
                                             expires_on=today + timedelta(days=PICKUP_DAYS)))


def expire_holds(library):
    store = library.store
    today = library.clock.today()
    expired = []
    for hold in sorted(store.holds(), key=_number):
        if hold.status == "ready" and hold.expires_on < today:
            expired.append(store.update_hold(replace(hold, status="expired")))
            make_next_ready(library, hold.barcode)
    return expired


def cancel_hold(library, hold_id):
    store = library.store
    hold = store.get_hold(hold_id)
    if hold.status not in ACTIVE:
        raise ValidationError(f"cannot cancel a hold that is {hold.status}")
    was_ready = hold.status == "ready"
    hold = store.update_hold(replace(hold, status="cancelled"))
    if was_ready:
        make_next_ready(library, hold.barcode)
    return hold
