"""Centres and candidates. See docs/centres.md."""

from datetime import date

from .errors import ValidationError
from .models import Candidate, Centre


def check_centre_number(number):
    if not isinstance(number, str) or len(number) != 5 or not number.isdigit():
        raise ValidationError(f"a centre number is five digits: {number!r}")


def new_centre(store, number, name):
    check_centre_number(number)
    if not isinstance(name, str) or not name.strip():
        raise ValidationError("a centre needs a name")
    if any(centre.number == number for centre in store.centres()):
        raise ValidationError(f"centre {number} is already registered")
    return store.add_centre(Centre(number, name.strip()))


def next_candidate_number(store, centre_number):
    """The next candidate number of a centre."""
    return f"{store.next_sequence(f'candidate:{centre_number}'):04d}"


def new_candidate(store, centre_number, name, born_on, arrangements=()):
    store.get_centre(centre_number)
    if not isinstance(name, str) or not name.strip():
        raise ValidationError("a candidate needs a name")
    if not isinstance(born_on, date):
        raise ValidationError("born_on must be a date")
    codes = tuple(arrangements)
    if not all(isinstance(code, str) and code for code in codes):
        raise ValidationError("arrangements are codes")
    number = next_candidate_number(store, centre_number)
    return store.add_candidate(Candidate(centre_number, number, name.strip(), born_on, codes))
