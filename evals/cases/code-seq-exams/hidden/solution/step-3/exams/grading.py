"""Weighted marks, totals, grade boundaries and grades. See docs/marks.md and docs/grading.md."""

from . import catalogue
from .errors import NotFound, ValidationError
from .models import Result
from .money import round_half_even


def weighted_mark(component, raw):
    """A raw mark scaled to the component's weighted maximum, rounded half even."""
    return round_half_even(raw * component.weighted_max, component.max_mark)


def uplifted(component, raw, percent):
    """The raw mark with a special consideration uplift added (docs/consideration.md)."""
    if not percent or component.kind == "coursework":
        return raw
    return min(raw + round_half_even(component.max_mark * percent, 100), component.max_mark)


def total_for(syllabus, marks, percent=0):
    """The weighted total of an entry: the sum of the rounded weighted marks. Absent counts 0."""
    return sum(weighted_mark(component, uplifted(component, marks[component.code].raw, percent))
               for component in syllabus.components if not marks[component.code].absent)


def all_absent(syllabus, marks):
    return all(marks[component.code].absent for component in syllabus.components)


def missing_components(syllabus, marks):
    return [component.code for component in syllabus.components if component.code not in marks]


def check_boundaries(level, boundaries, maximum):
    """Refuse a boundary set that does not follow docs/grading.md, "Boundaries"."""
    grades = catalogue.grades_for(level)
    if not isinstance(boundaries, dict) or set(boundaries) != set(grades):
        raise ValidationError(f"boundaries for level {level} must give exactly the grades {', '.join(grades)}")
    previous = None
    for grade in grades:
        value = boundaries[grade]
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValidationError(f"boundary for {grade} is not a whole number")
        if not 1 <= value <= maximum:
            raise ValidationError(f"boundary for {grade} must be from 1 to {maximum}")
        if previous is not None and value >= previous:
            raise ValidationError(f"boundary for {grade} must be below the boundary of the grade above")
        previous = value
    return dict(boundaries)


def grade_for(level, boundaries, total):
    """The grade a weighted total earns under a boundary set."""
    for grade in catalogue.grades_for(level):
        if total >= boundaries[grade]:
            return grade
    return "U"


def grade(store, today, entry):
    """Grade an entry as docs/grading.md says, store the result and return it."""
    if entry.status == "withdrawn":
        raise ValidationError(f"entry {entry.id} is withdrawn and cannot be graded")
    syllabus = catalogue.syllabus(entry.syllabus_code)
    recorded = {mark.component_code: mark for mark in store.marks(entry.id)}
    missing = missing_components(syllabus, recorded)
    if missing:
        raise ValidationError(f"entry {entry.id} has no mark for {', '.join(missing)}")
    try:
        boundaries = store.get_boundaries(entry.syllabus_code, entry.series_code)
    except NotFound:
        raise ValidationError(f"no boundaries for {entry.syllabus_code} in {entry.series_code}") from None
    if all_absent(syllabus, recorded):
        total, grade_ = 0, "X"
    else:
        consideration = store.find_consideration(entry.id)
        total = total_for(syllabus, recorded, consideration.percent if consideration else 0)
        grade_ = grade_for(syllabus.level, boundaries, total)
    result = store.set_result(Result(entry.id, total, grade_, today))
    entry.status = "resulted"
    store.update_entry(entry)
    return result
