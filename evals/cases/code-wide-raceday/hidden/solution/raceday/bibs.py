"""Race number allocation, as docs/bibs.md describes."""

from dataclasses import replace

from .errors import ValidationError


def barred(number):
    return number % 100 == 13


def allocate_bibs(store, race_id):
    store.get_race(race_id)
    entries = store.entries(race_id)
    for entry in entries:
        if entry.status == "withdrawn" and entry.bib is not None:
            store.update_entry(replace(entry, bib=None))
    live = [e for e in entries if e.status != "withdrawn"]
    held = {e.bib for e in live if e.bib is not None}
    given = {}
    number = 1
    for entry in sorted((e for e in live if e.bib is None), key=lambda e: (e.entered_on, e.runner_id)):
        while number in held or barred(number):
            number += 1
        held.add(number)
        store.update_entry(replace(entry, bib=number))
        given[entry.runner_id] = number
    return given


def assign_bib(store, race_id, runner_id, number):
    entry = store.get_entry(race_id, runner_id)
    if isinstance(number, bool) or not isinstance(number, int) or number < 1:
        raise ValidationError(f"bad number: {number!r}")
    if barred(number):
        raise ValidationError(f"number {number} is barred")
    for other in store.entries(race_id):
        if other.runner_id != runner_id and other.status != "withdrawn" and other.bib == number:
            raise ValidationError(f"number {number} is held by {other.runner_id}")
    return store.update_entry(replace(entry, bib=number))
