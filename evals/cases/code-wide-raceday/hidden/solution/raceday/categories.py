"""Age on race day and age categories."""

from .errors import ValidationError

# (lowest age in the band, band code), youngest first.
BANDS = (
    (0, "U20"),
    (20, "SEN"),
    (40, "V40"),
    (50, "V50"),
    (60, "V60"),
    (70, "V70"),
)

PREFIX = {"M": "M", "F": "W"}


def age_on(born_on, day):
    """Whole years from born_on to day."""
    if day < born_on:
        raise ValidationError("day is before the date of birth")
    age = day.year - born_on.year
    if (day.month, day.day) < (born_on.month, born_on.day):
        age -= 1
    return age


def band_for(age):
    band = BANDS[0][1]
    for lowest, code in BANDS:
        if age >= lowest:
            band = code
    return band


def category_for(born_on, sex, day):
    if sex not in PREFIX:
        raise ValidationError(f"unknown sex: {sex!r}")
    return PREFIX[sex] + band_for(age_on(born_on, day))


def category_of(runner, race):
    return category_for(runner.born_on, runner.sex, race.held_on)
