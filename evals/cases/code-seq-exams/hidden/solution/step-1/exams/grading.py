"""Weighted marks, totals, grade boundaries and grades. See docs/marks.md and docs/grading.md."""

from . import catalogue
from .errors import ValidationError
from .money import round_half_even


def weighted_mark(component, raw):
    """A raw mark scaled to the component's weighted maximum, rounded half even."""
    return round_half_even(raw * component.weighted_max, component.max_mark)


def total_for(syllabus, marks):
    """The weighted total of an entry: the sum of the rounded weighted marks. Absent counts 0."""
    return sum(weighted_mark(component, marks[component.code].raw)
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
