"""Age and member categories."""

from datetime import date

JUNIOR_AGE = 16
SENIOR_AGE = 65
LOAN_LIMITS = {"junior": 5, "adult": 12, "senior": 12}


def _birthday(born_on, year):
    try:
        return born_on.replace(year=year)
    except ValueError:  # 29 February in a year without one
        return date(year, 3, 1)


def age_on(born_on, day):
    """The number of birthdays had up to and including day."""
    years = day.year - born_on.year
    if day < _birthday(born_on, day.year):
        years -= 1
    return years


def member_category(member, day):
    """junior, adult or senior on day."""
    age = age_on(member.born_on, day)
    if age < JUNIOR_AGE:
        return "junior"
    if age >= SENIOR_AGE:
        return "senior"
    return "adult"
