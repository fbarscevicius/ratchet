"""The grade distribution of a syllabus. See docs/statistics.md."""

from . import catalogue, series as series_mod
from .errors import NotFound
from .models import GradeCount
from .money import round_half_even


def counted_grades(store, syllabus_code, series_code, centre_number=None):
    grades = []
    for entry in store.entries(centre_number=centre_number, series_code=series_code):
        if entry.syllabus_code != syllabus_code or entry.status == "withdrawn":
            continue
        try:
            grades.append(store.get_result(entry.id).grade)
        except NotFound:
            continue
    return grades


def distribution(grades, level):
    order = list(catalogue.grades_for(level)) + ["U"]
    graded = sum(1 for grade in grades if grade != "X")
    rows, running = [], 0
    for grade in order:
        count = grades.count(grade)
        running += count
        rows.append(GradeCount(grade, count, round_half_even(1000 * running, graded) if graded else 0))
    rows.append(GradeCount("X", grades.count("X"), None))
    return rows


def grade_distribution(store, syllabus_code, series_code, centre_number=None):
    syllabus = catalogue.syllabus(syllabus_code)
    series_mod.series(series_code)
    if centre_number is not None:
        store.get_centre(centre_number)
    return distribution(counted_grades(store, syllabus_code, series_code, centre_number), syllabus.level)
