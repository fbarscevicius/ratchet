"""Whole pence and the board's rounding rule (docs/README.md, "Conventions")."""

from .errors import ValidationError


def round_half_even(numerator, denominator):
    """numerator / denominator rounded to a whole number; an exact half goes to the even number."""
    if denominator <= 0:
        raise ValueError("denominator must be positive")
    quotient, remainder = divmod(numerator, denominator)
    twice = 2 * remainder
    if twice > denominator or (twice == denominator and quotient % 2 == 1):
        quotient += 1
    return quotient


def percent_bp(amount, basis_points):
    """basis_points / 100 percent of amount, rounded half even."""
    return round_half_even(amount * basis_points, 10000)


def format_pence(pence):
    """12345 -> '123.45', -5 -> '-0.05', 123456789 -> '1,234,567.89'."""
    sign = "-" if pence < 0 else ""
    pounds, rest = divmod(abs(pence), 100)
    return f"{sign}{pounds:,}.{rest:02d}"


def parse_pence(text):
    """'123.45' -> 12345. Two decimals are required; thousands separators are allowed."""
    cleaned = text.strip().replace(",", "")
    negative = cleaned.startswith("-")
    if negative:
        cleaned = cleaned[1:]
    whole, dot, cents = cleaned.partition(".")
    if not dot or len(cents) != 2 or not whole.isdigit() or not cents.isdigit():
        raise ValidationError(f"not an amount: {text!r}")
    value = int(whole) * 100 + int(cents)
    return -value if negative else value
