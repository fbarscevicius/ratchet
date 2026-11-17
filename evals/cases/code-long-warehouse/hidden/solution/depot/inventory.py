"""Stock levels, receiving and stock counts. See docs/stock.md."""

from datetime import date

from . import config, locations
from .errors import ShortDated, ValidationError
from .models import Lot
from .units import check_quantity


def lots_for(store, sku):
    return store.lots(sku)


def on_hand(store, sku):
    """Every each of the product in the building, in any zone."""
    return sum(lot.quantity for lot in store.lots(sku))


def allocated_from_lot(store, lot_code):
    """Eaches of one lot reserved for orders that have not shipped."""
    return sum(a.quantity for a in store.allocations(lot_code=lot_code, open_only=True))


def allocated(store, sku):
    """Eaches of the product reserved for orders that have not shipped."""
    return sum(a.quantity for a in store.allocations(open_only=True) if a.sku == sku)


def free_in_lot(store, lot):
    """Eaches of a lot not yet reserved."""
    return lot.quantity - allocated_from_lot(store, lot.lot_code)


def available(store, sku):
    """Eaches that can still be promised: on hand outside quarantine, less allocated."""
    held = sum(lot.quantity for lot in store.lots(sku) if not locations.is_quarantine(lot.location))
    return held - allocated(store, sku)


def receive(store, catalog, lot_code, sku, quantity, location, received_on, expires_on=None):
    """Book a new lot into stock and return it."""
    product = catalog.get(sku)
    if not isinstance(lot_code, str) or not lot_code.strip():
        raise ValidationError("lot code must be non-empty text")
    lot_code = lot_code.strip().upper()
    if store.has_lot(lot_code):
        raise ValidationError(f"lot code {lot_code} is already used")
    check_quantity(quantity)
    code = locations.normalise(location)
    if not isinstance(received_on, date):
        raise ValidationError("received_on must be a date")
    if product.perishable:
        if not isinstance(expires_on, date):
            raise ValidationError(f"{sku} is perishable: an expiry date is required")
        if (expires_on - received_on).days < config.MIN_RECEIPT_LIFE_DAYS:
            raise ShortDated(
                f"{lot_code} has {(expires_on - received_on).days} days of life left, "
                f"at least {config.MIN_RECEIPT_LIFE_DAYS} are needed"
            )
    elif expires_on is not None:
        raise ValidationError(f"{sku} is not perishable: lots carry no expiry date")
    lot = Lot(lot_code, product.sku, code, quantity, received_on, expires_on)
    store.add_lot(lot)
    return lot


def adjust(store, lot_code, counted):
    """Set a lot to a counted quantity. A count may not go below what is allocated."""
    if isinstance(counted, bool) or not isinstance(counted, int) or counted < 0:
        raise ValidationError(f"counted quantity must be a whole number of at least 0, got {counted!r}")
    lot = store.get_lot(lot_code)
    reserved = allocated_from_lot(store, lot.lot_code)
    if counted < reserved:
        raise ValidationError(f"{lot.lot_code}: {reserved} eaches are allocated, cannot count {counted}")
    difference = counted - lot.quantity
    lot.quantity = counted
    store.update_lot(lot)
    return difference


def move(store, lot_code, location):
    """Move a whole lot to another location."""
    lot = store.get_lot(lot_code)
    lot.location = locations.normalise(location)
    store.update_lot(lot)
    return lot


def stock_by_location(store, sku):
    """Eaches of the product per location code."""
    totals = {}
    for lot in store.lots(sku):
        totals[lot.location] = totals.get(lot.location, 0) + lot.quantity
    return dict(sorted(totals.items()))
