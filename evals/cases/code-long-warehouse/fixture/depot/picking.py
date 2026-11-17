"""Pick lists. See docs/allocation.md, section "Pick list"."""

from .models import PickLine


def pick_lines(store, order):
    """One pick line per open allocation of the order, unsorted."""
    lines = []
    for allocation in store.allocations(order_id=order.id, open_only=True):
        lot = store.get_lot(allocation.lot_code)
        lines.append(PickLine(lot.location, allocation.sku, allocation.lot_code, allocation.quantity))
    return lines


def walk_key(line):
    """Sort key for the order in which a picker visits pick lines."""
    return (line.location, line.sku, line.lot_code)


def pick_list(store, order):
    """The pick lines of an order in walking order."""
    return sorted(pick_lines(store, order), key=walk_key)


def pick_sheet(lines):
    """Plain text pick sheet, one row per pick line."""
    rows = [f"{'LOCATION':<10} {'SKU':<8} {'LOT':<12} {'QTY':>5}"]
    for line in lines:
        rows.append(f"{line.location:<10} {line.sku:<8} {line.lot_code:<12} {line.quantity:>5}")
    return "\n".join(rows) + "\n"
