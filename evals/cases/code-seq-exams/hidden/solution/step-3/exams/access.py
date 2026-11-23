"""Access arrangements: extra time and separate rooms for candidates who need them."""

from .errors import NotFound
from .models import Arrangement
from .money import round_half_even

ARRANGEMENTS = {
    a.code: a
    for a in (
        Arrangement("BI", "Bilingual dictionary", 10, False),
        Arrangement("BR", "Braille paper", 100, True),
        Arrangement("CO", "Coloured overlay", 0, False),
        Arrangement("CR", "Computer reader", 25, False),
        Arrangement("ET10", "Extra time, 10%", 10, False),
        Arrangement("ET25", "Extra time, 25%", 25, False),
        Arrangement("ET50", "Extra time, 50%", 50, False),
        Arrangement("LP", "Enlarged paper", 10, False),
        Arrangement("MP", "Modified language paper", 25, False),
        Arrangement("PA", "Practical assistant", 0, True),
        Arrangement("PR", "Prompter", 0, True),
        Arrangement("RB", "Supervised rest breaks", 0, False),
        Arrangement("RD", "Reader", 25, True),
        Arrangement("SC", "Scribe", 25, True),
        Arrangement("SL", "Sign language interpreter", 25, True),
        Arrangement("SR", "Separate room", 0, True),
        Arrangement("WP", "Word processor", 0, False),
    )
}


def arrangement(code):
    """The arrangement with this code. Raises NotFound."""
    try:
        return ARRANGEMENTS[code]
    except KeyError:
        raise NotFound(f"no access arrangement {code!r}") from None


def extra_time(arrangements):
    """The extra time, in percent, that a set of arrangements gives."""
    return max((arrangement(code).extra_time for code in arrangements), default=0)


def needs_separate_room(arrangements):
    return any(arrangement(code).separate_room for code in arrangements)


def adjusted_minutes(minutes, arrangements):
    """The length of a paper for a candidate with these arrangements."""
    return minutes + round_half_even(minutes * extra_time(arrangements), 100)
