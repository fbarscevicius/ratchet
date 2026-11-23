"""Holds on items that are out on loan."""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Optional

from .accounts import is_blocked
from .closures import next_open_day
from .errors import ValidationError
from .members import member_category

PICKUP_DAYS = 7
HOLD_LIMITS = {"junior": 3, "adult": 6, "senior": 6}
ACTIVE = ("waiting", "in_transit", "ready")


@dataclass
class Hold:
    id: str
    barcode: str
    member_id: str
    placed_on: date
    status: str = "waiting"
    ready_on: Optional[date] = None
    expires_on: Optional[date] = None
    pickup_branch: Optional[str] = None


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


def place_hold(library, member_id, barcode, pickup_branch=None):
    store = library.store
    member = store.get_member(member_id)
    store.get_item(barcode)
    pickup = member.home_branch if pickup_branch is None else pickup_branch
    store.get_branch(pickup)
    today = library.clock.today()
    item_holds = store.holds(barcode=barcode)
    loan = library.open_loan(barcode)
    on_shelf = loan is None and library.lost_loan(barcode) is None
    if on_shelf and not any(h.status in ACTIVE for h in item_holds):
        raise ValidationError(f"{barcode} is on the shelf")
    if loan is not None and loan.member_id == member_id:
        raise ValidationError(f"{member_id} has {barcode} on loan")
    if any(h.member_id == member_id and h.status in ACTIVE for h in item_holds):
        raise ValidationError(f"{member_id} already holds {barcode}")
    limit = HOLD_LIMITS[member_category(member, today)]
    if sum(h.status in ACTIVE for h in store.holds(member_id=member_id)) >= limit:
        raise ValidationError(f"{member_id} has {limit} active holds")
    if is_blocked(store, member_id):
        raise ValidationError(f"{member_id} is blocked")
    return store.add_hold(Hold(f"H{len(store.holds()) + 1}", barcode, member_id, today, pickup_branch=pickup))


def _ready(library, hold):
    today = library.clock.today()
    expires = next_open_day(library.store, hold.pickup_branch, today + timedelta(days=PICKUP_DAYS))
    return library.store.update_hold(replace(hold, status="ready", ready_on=today, expires_on=expires))


def make_next_ready(library, barcode, location):
    """Make the first hold in the item's queue ready, or in transit when the item is elsewhere."""
    waiting = queue(library.store, barcode)
    if not waiting:
        return None
    first = waiting[0]
    if first.pickup_branch == location:
        return _ready(library, first)
    return library.store.update_hold(replace(first, status="in_transit"))


def receive_item(library, barcode, branch):
    store = library.store
    store.get_item(barcode)
    store.get_branch(branch)
    moving = hold_with_status(store, barcode, "in_transit")
    if moving is None:
        raise ValidationError(f"{barcode} is not in transit")
    if moving.pickup_branch != branch:
        raise ValidationError(f"{barcode} is going to {moving.pickup_branch}")
    return _ready(library, moving)


def expire_holds(library):
    store = library.store
    today = library.clock.today()
    expired = []
    for hold in sorted(store.holds(), key=_number):
        if hold.status == "ready" and hold.expires_on < today:
            expired.append(store.update_hold(replace(hold, status="expired")))
            make_next_ready(library, hold.barcode, hold.pickup_branch)
    return expired


def cancel_hold(library, hold_id):
    store = library.store
    hold = store.get_hold(hold_id)
    if hold.status not in ("waiting", "ready"):
        raise ValidationError(f"cannot cancel a hold that is {hold.status}")
    was_ready = hold.status == "ready"
    hold = store.update_hold(replace(hold, status="cancelled"))
    if was_ready:
        make_next_ready(library, hold.barcode, hold.pickup_branch)
    return hold
