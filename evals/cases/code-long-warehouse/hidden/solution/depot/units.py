"""Units of measure and pack sizes. See docs/units.md."""

from .errors import ValidationError

UOMS = ("EA", "INNER", "CASE")


def normalise_uom(uom):
    """Upper-case and check a unit name."""
    if not isinstance(uom, str):
        raise ValidationError(f"unit must be text, got {uom!r}")
    name = uom.strip().upper()
    if name not in UOMS:
        raise ValidationError(f"unknown unit {uom!r}")
    return name


def pack_factor(product, uom):
    """How many eaches one unit of `uom` holds for this product."""
    name = normalise_uom(uom)
    if name == "EA":
        return 1
    if name == "INNER":
        return product.inner_qty
    return product.inner_qty * product.inners_per_case


def check_quantity(quantity, what="quantity"):
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        raise ValidationError(f"{what} must be a positive whole number, got {quantity!r}")
    return quantity


def to_each(product, quantity, uom="EA"):
    """Convert a quantity in `uom` to eaches."""
    check_quantity(quantity)
    return quantity * pack_factor(product, uom)


def whole_packs(product, eaches, uom):
    """Split eaches into whole units of `uom` and the eaches left over."""
    return divmod(eaches, pack_factor(product, uom))


def describe_pack(product):
    """Short text such as '6 x 4' or 'single' for labels."""
    if product.inner_qty == 1 and product.inners_per_case == 1:
        return "single"
    if product.inner_qty == 1:
        return f"case of {product.inners_per_case}"
    return f"{product.inners_per_case} x {product.inner_qty}"
