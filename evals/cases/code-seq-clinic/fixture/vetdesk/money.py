"""Money in integer pence."""

from .errors import ValidationError


def round_half_even(numerator, denominator):
    """numerator / denominator rounded to a whole number, an exact half to the even number."""
    if denominator == 0:
        raise ValidationError("division by zero")
    if denominator < 0:
        numerator, denominator = -numerator, -denominator
    quotient, remainder = divmod(numerator, denominator)
    twice = 2 * remainder
    if twice > denominator or (twice == denominator and quotient % 2 == 1):
        quotient += 1
    return quotient


def format_pence(pence):
    """1250 -> '12.50', -5 -> '-0.05'."""
    sign = "-" if pence < 0 else ""
    pounds, rest = divmod(abs(pence), 100)
    return f"{sign}{pounds:,}.{rest:02d}"
