"""Entries and withdrawals. See docs/entries.md."""

from . import catalogue, series as series_mod
from .errors import EntryClosed, ValidationError
from .models import Entry

FEE_BANDS = ("standard", "late", "very_late")


def fee_band(series, day):
    """The fee band of an entry made on `day` for `series`. Raises EntryClosed when entries are closed."""
    if day <= series.entry_deadline:
        return "standard"
    if day <= series.late_deadline:
        return "late"
    if day < series.first_exam:
        return "very_late"
    raise EntryClosed(f"entries for {series.code} closed on {series.first_exam}")


def entry_id(store):
    return f"E{store.next_sequence('entry'):06d}"


def new_entry(store, today, centre_number, candidate_number, syllabus_code, series_code):
    store.get_candidate(centre_number, candidate_number)
    catalogue.syllabus(syllabus_code)
    series = series_mod.series(series_code)
    band = fee_band(series, today)
    for entry in store.entries(centre_number=centre_number, series_code=series_code,
                               candidate_number=candidate_number):
        if entry.syllabus_code == syllabus_code and entry.status != "withdrawn":
            raise ValidationError(
                f"candidate {candidate_number} is already entered for {syllabus_code} in {series_code}")
    entry = Entry(entry_id(store), centre_number, candidate_number, syllabus_code, series_code,
                  today, band)
    return store.add_entry(entry)


def withdraw(store, today, entry):
    if entry.status != "entered":
        raise ValidationError(f"entry {entry.id} is {entry.status} and cannot be withdrawn")
    series = series_mod.series(entry.series_code)
    if today >= series.results_on:
        raise ValidationError(f"entry {entry.id}: withdrawals for {series.code} have closed")
    entry.status = "withdrawn"
    entry.withdrawn_on = today
    return store.update_entry(entry)


def sort_key(entry):
    return (entry.candidate_number, entry.syllabus_code, entry.id)
