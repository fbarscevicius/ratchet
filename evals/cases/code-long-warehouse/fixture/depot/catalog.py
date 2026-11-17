"""The product catalogue. See docs/catalog.md."""

from .errors import NotFound, ValidationError
from .models import TAX_CLASSES, Product


def validate_product(product):
    """Raise ValidationError when a product record breaks a catalogue rule."""
    if not isinstance(product, Product):
        raise ValidationError("not a Product")
    if not isinstance(product.sku, str) or not product.sku.strip():
        raise ValidationError("sku must be non-empty text")
    if product.sku != product.sku.strip().upper():
        raise ValidationError(f"sku must be upper case without spaces: {product.sku!r}")
    if not isinstance(product.unit_price_cents, int) or product.unit_price_cents < 0:
        raise ValidationError(f"{product.sku}: unit price must be a whole number of cents")
    if product.tax_class not in TAX_CLASSES:
        raise ValidationError(f"{product.sku}: unknown tax class {product.tax_class!r}")
    for name in ("inner_qty", "inners_per_case"):
        value = getattr(product, name)
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValidationError(f"{product.sku}: {name} must be a whole number of at least 1")
    for name in ("reorder_point", "reorder_qty"):
        value = getattr(product, name)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValidationError(f"{product.sku}: {name} must be a whole number of at least 0")
    return product


class Catalog:
    """Products by sku."""

    def __init__(self, products=()):
        self._products = {}
        for product in products:
            self.add(product)

    def add(self, product):
        validate_product(product)
        if product.sku in self._products:
            raise ValidationError(f"duplicate sku {product.sku}")
        self._products[product.sku] = product
        return product

    def get(self, sku):
        try:
            return self._products[sku]
        except KeyError:
            raise NotFound(f"no product {sku!r}") from None

    def __contains__(self, sku):
        return sku in self._products

    def __len__(self):
        return len(self._products)

    def products(self):
        """All products, sorted by sku."""
        return [self._products[sku] for sku in sorted(self._products)]

    def perishables(self):
        return [p for p in self.products() if p.perishable]
