"""Money helpers. All amounts are integers in minor units (pence)."""

from .errors import ValidationError


def div_half_up(numerator, denominator):
    """Integer division that rounds halves away from zero.

    The denominator must be positive.
    """
    if denominator <= 0:
        raise ValueError("denominator must be positive")
    sign = -1 if numerator < 0 else 1
    magnitude = abs(numerator)
    return sign * ((2 * magnitude + denominator) // (2 * denominator))


def percent_bp(amount, basis_points):
    """Return amount * basis_points / 10000, rounded half up."""
    return div_half_up(amount * basis_points, 10000)


def format_money(minor):
    """Format minor units as a plain decimal string such as '12.30'."""
    whole, cents = divmod(abs(minor), 100)
    sign = "-" if minor < 0 else ""
    return f"{sign}{whole:,}.{cents:02d}"


def parse_money(text):
    """Parse '12.30' or '1,234.5' into minor units."""
    cleaned = text.strip().replace(",", "")
    negative = cleaned.startswith("-")
    if negative:
        cleaned = cleaned[1:]
    whole, _, frac = cleaned.partition(".")
    if not whole.isdigit() or (frac and not frac.isdigit()) or len(frac) > 2:
        raise ValidationError(f"not a money amount: {text!r}")
    minor = int(whole) * 100 + int((frac + "00")[:2])
    return -minor if negative else minor


def ceil_div(numerator, denominator):
    """Integer ceiling division for positive denominators."""
    return -((-numerator) // denominator)


def sum_minor(amounts):
    """Sum an iterable of minor-unit amounts."""
    total = 0
    for amount in amounts:
        total += amount
    return total


def split_even(total, parts):
    """Split `total` into `parts` shares that add up exactly, earlier shares get the remainder."""
    if parts < 1:
        raise ValueError("parts must be at least 1")
    base, extra = divmod(total, parts)
    return [base + (1 if i < extra else 0) for i in range(parts)]


def negate(amount):
    return -amount
