"""Management reports. These are read by the operations team every Monday."""

from collections import Counter
from datetime import timedelta

from . import inventory
from .money import format_cents


def stock_valuation(store, catalog):
    """Value of stock on hand per sku at list price, in cents, sorted by sku."""
    values = {}
    for product in catalog.products():
        quantity = inventory.on_hand(store, product.sku)
        if quantity:
            values[product.sku] = quantity * product.unit_price_cents
    return values


def total_valuation(store, catalog):
    return sum(stock_valuation(store, catalog).values())


def expiring_lots(store, today, within_days):
    """Dated lots with stock that expire within `within_days` days of today, soonest first."""
    limit = today + timedelta(days=within_days)
    found = [
        lot for lot in store.lots()
        if lot.expires_on is not None and lot.quantity > 0 and lot.expires_on <= limit
    ]
    return sorted(found, key=lambda lot: (lot.expires_on, lot.lot_code))


def order_status_counts(store):
    """How many orders are in each status."""
    return dict(sorted(Counter(order.status for order in store.orders()).items()))


def lot_ageing(store, today):
    """Lots grouped by age bands of 30 days since receipt."""
    bands = {}
    for lot in store.lots():
        if lot.quantity <= 0:
            continue
        age = (today - lot.received_on).days
        band = f"{(age // 30) * 30}-{(age // 30) * 30 + 29}"
        bands.setdefault(band, []).append(lot.lot_code)
    return dict(sorted(bands.items(), key=lambda item: int(item[0].split("-")[0])))


def valuation_text(store, catalog):
    """Plain text stock valuation."""
    values = stock_valuation(store, catalog)
    rows = [f"{sku:<8} {format_cents(cents):>14}" for sku, cents in values.items()]
    rows.append(f"{'TOTAL':<8} {format_cents(sum(values.values())):>14}")
    return "\n".join(rows) + "\n"
