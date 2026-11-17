"""Discount rules. Percentages are expressed in basis points (1% = 100)."""

from collections import namedtuple

from datetime import date

from . import config
from .errors import InvalidPromoCode
from .money import percent_bp

Promo = namedtuple("Promo", "code bp first last")

TIER_BP = {"standard": 0, "silver": 500, "gold": 1000, "staff": 0}

PROMOS = {
    "SPRING15": Promo("SPRING15", 1500, date(2026, 3, 1), date(2026, 5, 31)),
}


def normalise_code(code):
    return code.strip().upper()


def tier_bp(tier):
    return TIER_BP.get(tier, 0)


def promo_bp(code, day):
    """Basis points for a promo code on local date `day`, 0 if not usable."""
    promo = PROMOS.get(normalise_code(code))
    if promo is None or not promo.first <= day <= promo.last:
        raise InvalidPromoCode(f"promo code not valid: {code}")
    return promo.bp


def combine(parts):
    """Combine several discount percentages into one."""
    return min(sum(parts), config.DISCOUNT_CAP_BP)


def discount_bp(tier, promo_code, day, billed_minutes):
    """Total discount in basis points for a booking."""
    parts = [tier_bp(tier)]
    if promo_code:
        parts.append(promo_bp(promo_code, day))
    if billed_minutes >= config.LONG_BOOKING_MINUTES:
        parts.append(config.LONG_BOOKING_BP)
    return combine(parts)


def discount_amount(room_minor, bp):
    """Money taken off room hire for a discount of `bp` basis points."""
    return percent_bp(room_minor, bp)
