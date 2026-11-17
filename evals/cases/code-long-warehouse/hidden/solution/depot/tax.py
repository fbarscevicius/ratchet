"""Tax on quotes and invoices. See docs/tax.md."""

from .errors import ValidationError
from .money import percent_bp

RATES_BP = {"standard": 2000, "reduced": 500, "zero": 0}


def rate_for(tax_class):
    try:
        return RATES_BP[tax_class]
    except KeyError:
        raise ValidationError(f"unknown tax class {tax_class!r}") from None


def line_tax(line):
    """Tax on one priced line."""
    return percent_bp(line.net_cents, rate_for(line.tax_class))


def tax_for(lines, customer, charge_cents=0):
    """Total tax on priced lines plus a standard-rated charge, once per tax class."""
    if customer.export:
        return 0
    totals = net_by_class(lines)
    totals["standard"] = totals.get("standard", 0) + charge_cents
    return sum(percent_bp(amount, rate_for(name)) for name, amount in totals.items())


def net_by_class(lines):
    """Line nets added up per tax class."""
    totals = {}
    for line in lines:
        totals[line.tax_class] = totals.get(line.tax_class, 0) + line.net_cents
    return totals
