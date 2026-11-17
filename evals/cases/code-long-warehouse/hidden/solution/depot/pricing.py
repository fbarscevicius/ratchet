"""Line prices, discounts and totals. See docs/pricing.md."""

from . import tax
from .errors import ValidationError
from .models import Priced, PricedLine
from .money import percent_bp

# (eaches at or above, break in basis points), largest first. Table from DR-3.
QUANTITY_BREAKS = (
    (720, 800),
    (360, 500),
    (120, 300),
)

# Small order charge: DR-4 threshold, DR-8 amount.
SMALL_ORDER_THRESHOLD_CENTS = 15000
SMALL_ORDER_CHARGE_CENTS = 995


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
    break_amount = percent_bp(gross, break_bp(eaches))
    after_break = gross - break_amount
    account_amount = percent_bp(after_break, customer.discount_bp)
    return PricedLine(
        sku=product.sku,
        eaches=eaches,
        gross_cents=gross,
        discount_cents=break_amount + account_amount,
        net_cents=after_break - account_amount,
        tax_class=product.tax_class,
    )


def price(catalog, customer, items):
    """Price a list of (sku, eaches) pairs for a customer."""
    lines = tuple(price_line(catalog.get(sku), eaches, customer) for sku, eaches in items)
    goods = sum(line.net_cents for line in lines)
    charge = small_order_charge(goods)
    tax_cents = tax.tax_for(lines, customer, charge)
    return Priced(
        lines=lines,
        goods_cents=goods,
        charge_cents=charge,
        tax_cents=tax_cents,
        total_cents=goods + charge + tax_cents,
    )


def small_order_charge(goods_cents):
    """The small order charge for a goods total."""
    return SMALL_ORDER_CHARGE_CENTS if goods_cents < SMALL_ORDER_THRESHOLD_CENTS else 0


def margin_report(catalog, priced, costs):
    """Gross margin per sku given unit costs in cents. Used by the sales team."""
    report = {}
    for line in priced.lines:
        cost = costs.get(line.sku)
        if cost is None:
            continue
        report[line.sku] = line.net_cents - cost * line.eaches
    return report
