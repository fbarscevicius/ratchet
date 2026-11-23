"""The fee schedule. See docs/fees.md."""

from . import catalogue
from .errors import NotFound
from .money import round_half_even

ENTRY_FEES = {
    "2100": 3870, "2110": 3870, "2120": 4120, "2130": 4120, "2140": 4120, "2150": 4395,
    "2160": 4395, "2170": 4510, "2180": 5230, "3100": 12135, "3110": 11860, "3120": 11860, "3130": 12680,
    "3140": 12680, "3150": 12685, "3160": 11945, "3170": 13115, "3180": 11945,
}
LATE_SURCHARGE = 1800
REPLACEMENT_CERTIFICATE = 3800

# service: (name, fee, charged per component, window days, kinds covered, levels)
SERVICES = {
    "ER1": ("Clerical re-check", 1240, False, 30, ("written", "practical", "coursework"), ("STD", "ADV")),
    "ER2": ("Review of marking", 4760, True, 30, ("written", "practical"), ("STD", "ADV")),
    "ER2P": ("Priority review of marking", 6310, True, 10, ("written", "practical"), ("ADV",)),
    "ER3": ("Copy of marked script", 1490, True, 30, ("written",), ("STD", "ADV")),
}


def entry_fee(syllabus_code):
    try:
        return ENTRY_FEES[syllabus_code]
    except KeyError:
        raise NotFound(f"no entry fee for {syllabus_code!r}") from None


def entry_fee_code(syllabus_code):
    return "E" + syllabus_code


def very_late_surcharge(syllabus_code):
    return round_half_even(entry_fee(syllabus_code) * 50, 100)


def surcharge(fee_band, syllabus_code):
    """(code, description, amount) of the surcharge of a fee band, or None."""
    if fee_band == "late":
        return ("LATE", "Late entry", LATE_SURCHARGE)
    if fee_band == "very_late":
        return ("VLATE", "Very late entry", very_late_surcharge(syllabus_code))
    return None


def syllabus_title(syllabus_code):
    return catalogue.syllabus(syllabus_code).title
