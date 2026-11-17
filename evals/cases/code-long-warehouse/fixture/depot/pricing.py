"""Line prices, discounts and totals. See docs/pricing.md."""

from . import tax
from .errors import ValidationError
from .models import Priced, PricedLine
from .money import percent_bp

# (eaches at or above, break in basis points), largest first.
QUANTITY_BREAKS = (
    (480, 600),
    (120, 300),
)


def break_bp(eaches):
    """The quantity break, in basis points, for a line of `eaches`."""
    for threshold, basis_points in QUANTITY_BREAKS:
        if eaches >= threshold:
            return basis_points
    return 0


def price_line(product, eaches, customer):
    """Price `eaches` of one product for one customer."""
    if isinstance(eaches, bool) or not isinstance(eaches, int) or eaches <= 0:
        raise ValidationError(f"{product.sku}: eaches must be a positive whole number")
    gross = product.unit_price_cents * eaches
    total_bp = break_bp(eaches) + customer.discount_bp
    discount = percent_bp(gross, total_bp)
    return PricedLine(
        sku=product.sku,
        eaches=eaches,
        gross_cents=gross,
        discount_cents=discount,
        net_cents=gross - discount,
        tax_class=product.tax_class,
    )


def price(catalog, customer, items):
    """Price a list of (sku, eaches) pairs for a customer."""
    lines = tuple(price_line(catalog.get(sku), eaches, customer) for sku, eaches in items)
    goods = sum(line.net_cents for line in lines)
    tax_cents = tax.tax_for(lines, customer)
    return Priced(
        lines=lines,
        goods_cents=goods,
        charge_cents=0,
        tax_cents=tax_cents,
        total_cents=goods + tax_cents,
    )


def margin_report(catalog, priced, costs):
    """Gross margin per sku given unit costs in cents. Used by the sales team."""
    report = {}
    for line in priced.lines:
        cost = costs.get(line.sku)
        if cost is None:
            continue
        report[line.sku] = line.net_cents - cost * line.eaches
    return report
