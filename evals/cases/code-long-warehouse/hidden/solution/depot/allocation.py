"""Allocate order lines to lots. See docs/allocation.md."""

from collections import defaultdict
from datetime import date

from . import config, inventory, locations
from .errors import InsufficientStock, ValidationError
from .models import Allocation


def allocation_key(lot):
    """Sort key for the order in which lots are used."""
    return (lot.expires_on or date.max, lot.received_on, lot.lot_code)


def min_life_for(customer):
    """The shortest remaining shelf life, in days, the customer accepts."""
    if customer.min_life_days is not None:
        return customer.min_life_days
    return config.DEFAULT_MIN_LIFE_DAYS


def remaining_life(lot, on_day):
    """Days from `on_day` to the lot's expiry, or None for undated lots."""
    if lot.expires_on is None:
        return None
    return (lot.expires_on - on_day).days


def is_sellable(lot, ship_on, min_life):
    """True when the lot may be sent on an order shipping on `ship_on`."""
    if locations.is_quarantine(lot.location):
        return False
    life = remaining_life(lot, ship_on)
    return life is None or life >= min_life


def candidate_lots(store, sku, ship_on, min_life):
    """Sellable lots of a product, in allocation order."""
    lots = [lot for lot in store.lots(sku) if is_sellable(lot, ship_on, min_life)]
    return sorted(lots, key=allocation_key)


def plan_line(store, order, line_no, line, min_life, planned):
    """Allocations for one line. `planned` holds eaches already taken per lot."""
    need = line.eaches
    result = []
    for lot in candidate_lots(store, line.sku, order.ship_on, min_life):
        if need == 0:
            break
        free = inventory.free_in_lot(store, lot) - planned[lot.lot_code]
        if free <= 0:
            continue
        take = min(free, need)
        planned[lot.lot_code] += take
        result.append(Allocation(order.id, line_no, line.sku, lot.lot_code, take))
        need -= take
    return result, need


def allocate(store, order, customer):
    """Reserve stock for every line of an open order.

    A short line takes what the sellable lots have and backorders the rest.
    For a ship_complete customer a short line raises InsufficientStock and
    nothing is allocated.
    """
    if order.status != "open":
        raise ValidationError(f"order {order.id} is {order.status}, only open orders can be allocated")
    min_life = min_life_for(customer)
    planned = defaultdict(int)
    plan = []
    for line_no, line in enumerate(order.lines):
        allocations, short = plan_line(store, order, line_no, line, min_life, planned)
        if short and customer.ship_complete:
            raise InsufficientStock(f"order {order.id}: {line.sku} is short by {short} eaches")
        plan.append((line, allocations, short))
    kept = []
    for line, allocations, short in plan:
        line.allocated = sum(a.quantity for a in allocations)
        line.backordered = short
        kept.extend(allocations)
    store.set_allocations(order.id, kept)
    order.status = "partial" if any(short for _, _, short in plan) else "allocated"
    store.update_order(order)
    return order


def release(store, order):
    """Drop the open allocations of an order and reopen it."""
    if order.status not in ("allocated", "partial"):
        raise ValidationError(f"order {order.id} is {order.status}, nothing to release")
    store.set_allocations(order.id, [])
    for line in order.lines:
        line.allocated = 0
        line.backordered = 0
    order.status = "open"
    store.update_order(order)
    return order
