"""Examination series and their key dates. See docs/entries.md, "Series"."""

from datetime import date

from .errors import NotFound
from .models import Series

SERIES = {
    s.code: s
    for s in (
        Series("2026J", date(2026, 2, 21), date(2026, 3, 31), date(2026, 5, 11), date(2026, 8, 13)),
        Series("2026N", date(2026, 10, 4), date(2026, 10, 18), date(2026, 11, 2), date(2027, 1, 14)),
        Series("2027J", date(2027, 2, 21), date(2027, 3, 31), date(2027, 5, 10), date(2027, 8, 12)),
    )
}


def series(code):
    """The series with this code. Raises NotFound."""
    try:
        return SERIES[code]
    except KeyError:
        raise NotFound(f"no series {code!r}") from None


def all_series():
    return [SERIES[code] for code in sorted(SERIES)]
