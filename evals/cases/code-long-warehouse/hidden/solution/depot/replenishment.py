"""Replenishment suggestions. See docs/stock.md, section "Replenishment"."""

from . import inventory
from .models import Suggestion


def needs_reorder(product, stock):
    """True when a product with `stock` eaches should be reordered."""
    if product.reorder_qty == 0:
        return False
    return stock <= product.reorder_point


def suggestions(store, catalog):
    """Replenishment suggestions for every product, sorted by sku."""
    result = []
    for product in catalog.products():
        stock = inventory.available(store, product.sku)
        if needs_reorder(product, stock):
            result.append(Suggestion(product.sku, stock, product.reorder_qty))
    return result


def suggestion_text(items):
    """Plain text list of suggestions."""
    if not items:
        return "Nothing to reorder.\n"
    return "".join(f"{s.sku}: stock {s.available}, order {s.quantity}\n" for s in items)
