"""Money helpers. Amounts are integer cents; percentages are basis points."""

from .errors import ValidationError

BP_PER_WHOLE = 10000


def round_half_even(numerator, denominator):
    """numerator / denominator rounded to an integer, an exact half to the even neighbour."""
    if denominator <= 0:
        raise ValueError("denominator must be positive")
    quotient, remainder = divmod(numerator, denominator)
    twice = 2 * remainder
    if twice > denominator or (twice == denominator and quotient % 2 == 1):
        quotient += 1
    return quotient


def percent_bp(amount, basis_points):
    """basis_points of amount, in cents, rounded half to even."""
    return round_half_even(amount * basis_points, BP_PER_WHOLE)


def format_cents(cents):
    """Write cents as text with a thousands comma: 123456 -> '1,234.56'."""
    sign = "-" if cents < 0 else ""
    whole, part = divmod(abs(cents), 100)
    return f"{sign}{whole:,}.{part:02d}"


def parse_cents(text):
    """Read '12.30', '1,234.5' or '7' as cents. Raise ValidationError otherwise."""
    cleaned = str(text).strip().replace(",", "")
    negative = cleaned.startswith("-")
    if negative:
        cleaned = cleaned[1:]
    if not cleaned:
        raise ValidationError(f"not an amount: {text!r}")
    whole, _, part = cleaned.partition(".")
    if not whole.isdigit() or (part and not part.isdigit()) or len(part) > 2:
        raise ValidationError(f"not an amount: {text!r}")
    cents = int(whole) * 100 + int((part or "0").ljust(2, "0"))
    return -cents if negative else cents


def split_evenly(total, parts):
    """Split total cents into `parts` integers that differ by at most one cent."""
    if parts <= 0:
        raise ValueError("parts must be positive")
    base, extra = divmod(total, parts)
    return [base + 1 if index < extra else base for index in range(parts)]
