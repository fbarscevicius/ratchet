"""Price calculation for a booking."""

from dataclasses import dataclass
from typing import Tuple

from . import config
from .discounts import discount_amount, discount_bp
from .extras import clean_extras, extra_lines
from .holidays import is_public_holiday
from .money import div_half_up, ceil_div, percent_bp
from .timeutil import local_date
from .timeutil import minutes_between


@dataclass(frozen=True)
class Quote:
    room_id: str
    billed_minutes: int
    base_minor: int
    surcharge_minor: int
    room_minor: int
    discount_bp: int
    discount_minor: int
    extras_minor: int
    net_minor: int
    extra_lines: Tuple[Tuple[str, int, int], ...] = ()


def billed_minutes(start, end):
    """Minutes charged for the span."""
    block = config.BILLING_BLOCK_MINUTES
    return ceil_div(minutes_between(start, end), block) * block


def is_weekend_day(day):
    """True for Saturday, Sunday and public holidays."""
    return day.weekday() >= 5 or is_public_holiday(day)


def build_quote(room, start, end, offset_minutes, tier="standard", extras=None, promo_code=None):
    """Price a span in `room`. `start` and `end` are UTC instants."""
    extras = clean_extras(extras)
    minutes = billed_minutes(start, end)
    base = div_half_up(room.hourly_rate * minutes, 60)

    day = local_date(start, offset_minutes)
    surcharge = 0
    if is_weekend_day(day):
        surcharge = percent_bp(base, config.WEEKEND_SURCHARGE_BP)
    room_minor = base + surcharge

    bp = discount_bp(tier, promo_code, day, minutes)
    discount = discount_amount(room_minor, bp)

    lines = tuple(extra_lines(extras))
    extras_minor = sum(amount for _, _, amount in lines)
    return Quote(
        room_id=room.id,
        billed_minutes=minutes,
        base_minor=base,
        surcharge_minor=surcharge,
        room_minor=room_minor,
        discount_bp=bp,
        discount_minor=discount,
        extras_minor=extras_minor,
        net_minor=room_minor - discount + extras_minor,
        extra_lines=lines,
    )


def quote_rows(quote):
    """Label and amount pairs describing a quote, for display."""
    rows = [("Base", quote.base_minor)]
    if quote.surcharge_minor:
        rows.append(("Weekend surcharge", quote.surcharge_minor))
    if quote.discount_minor:
        rows.append(("Discount", -quote.discount_minor))
    for name, qty, amount in quote.extra_lines:
        rows.append((f"{name} x{qty}", amount))
    rows.append(("Net", quote.net_minor))
    return rows


def cheaper(first, second):
    """The quote with the lower net price, the first one on a tie."""
    return second if second.net_minor < first.net_minor else first
