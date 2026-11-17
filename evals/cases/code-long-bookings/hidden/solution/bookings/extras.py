"""Add-on catalogue. Prices are per unit, in minor units."""

from .errors import ValidationError

EXTRA_UNIT_PRICES = {
    "projector": 2500,
    "catering": 1200,
    "recording": 4999,
}


def clean_extras(extras):
    """Return a validated copy of an extras mapping of name -> quantity."""
    cleaned = {}
    for name, qty in (extras or {}).items():
        if name not in EXTRA_UNIT_PRICES:
            raise ValidationError(f"unknown extra: {name}")
        if isinstance(qty, bool) or not isinstance(qty, int) or qty < 1:
            raise ValidationError(f"extra quantity must be a positive integer: {name}")
        cleaned[name] = qty
    return cleaned


def extra_amount(name, qty):
    """Price of one extras line."""
    return EXTRA_UNIT_PRICES[name] * qty


def extra_lines(extras):
    """Return (name, quantity, amount) tuples sorted by name."""
    return [(name, qty, extra_amount(name, qty)) for name, qty in sorted(extras.items())]


def describe_extras(extras):
    """Human readable summary such as 'catering x10, projector x1'."""
    return ", ".join(f"{name} x{qty}" for name, qty in sorted(extras.items()))
