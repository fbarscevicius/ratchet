"""Enquiries about results. See docs/enquiries.md."""

from datetime import timedelta

from . import catalogue, fees, grading, series as series_mod
from .errors import NotFound, ValidationError
from .marks import check_mark
from .models import Enquiry


def _service(code):
    try:
        return fees.SERVICES[code]
    except (KeyError, TypeError):
        raise ValidationError(f"unknown service {code!r}") from None


def covered_components(syllabus, marks, service, component_codes):
    """The component codes an enquiry covers, in component order."""
    _, _, _, _, kinds, _ = _service(service)
    codes = list(component_codes)
    if service == "ER1":
        if codes:
            raise ValidationError("a clerical re-check covers every component; name none")
        return tuple(c.code for c in syllabus.components if not marks[c.code].absent)
    if not codes:
        raise ValidationError(f"{service} needs at least one component")
    if len(set(codes)) != len(codes):
        raise ValidationError("a component is named twice")
    for code in codes:
        try:
            component = syllabus.component(code)
        except NotFound:
            raise ValidationError(f"{syllabus.code} has no component {code!r}") from None
        if component.kind not in kinds:
            raise ValidationError(f"{service} does not cover {component.kind} components")
        if marks[code].absent:
            raise ValidationError(f"the candidate was absent from {code}")
    return tuple(c.code for c in syllabus.components if c.code in codes)


def request(store, today, entry, service, component_codes=()):
    name, fee, per_component, window, kinds, levels = _service(service)
    try:
        result = store.get_result(entry.id)
    except NotFound:
        raise ValidationError(f"entry {entry.id} has no result") from None
    if result.grade == "X":
        raise ValidationError(f"entry {entry.id} was absent from every component")
    series = series_mod.series(entry.series_code)
    if not series.results_on <= today <= series.results_on + timedelta(days=window):
        raise ValidationError(f"{service} for {series.code} is open from {series.results_on} "
                              f"for {window} days")
    syllabus = catalogue.syllabus(entry.syllabus_code)
    if syllabus.level not in levels:
        raise ValidationError(f"{service} is not offered at {syllabus.level} level")
    marks = {mark.component_code: mark for mark in store.marks(entry.id)}
    codes = covered_components(syllabus, marks, service, component_codes)
    if any(q.status == "open" for q in store.enquiries(entry.id)):
        raise ValidationError(f"entry {entry.id} already has an open enquiry")
    amount = fee * len(codes) if per_component else fee
    enquiry = Enquiry(f"Q{store.next_sequence('enquiry'):06d}", entry.id, service, codes, today, amount,
                      result.grade)
    return store.add_enquiry(enquiry)


def complete(store, today, enquiry, marks):
    if enquiry.status != "open":
        raise ValidationError(f"enquiry {enquiry.id} is {enquiry.status}")
    if not isinstance(marks, dict):
        raise ValidationError("marks must be a dict")
    entry = store.get_entry(enquiry.entry_id)
    syllabus = catalogue.syllabus(entry.syllabus_code)
    if enquiry.service == "ER3":
        if marks:
            raise ValidationError("a copy of a marked script changes no mark")
        enquiry.new_grade = enquiry.old_grade
    else:
        for code, raw in marks.items():
            if code not in enquiry.component_codes:
                raise ValidationError(f"enquiry {enquiry.id} does not cover component {code!r}")
            check_mark(syllabus.component(code), raw, False)
        for code, raw in marks.items():
            mark = store.get_mark(entry.id, code)
            mark.raw = raw
            store.set_mark(mark)
        result = grading.grade(store, today, store.get_entry(entry.id))
        enquiry.new_grade = result.grade
        enquiry.fee_waived = enquiry.new_grade != enquiry.old_grade
    enquiry.status = "completed"
    enquiry.completed_on = today
    return store.update_enquiry(enquiry)
