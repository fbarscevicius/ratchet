"""The results list of a centre. See docs/results.md."""

from .errors import NotFound
from .models import ResultRow


def result_rows(store, centre_number, series_code):
    rows = []
    for entry in store.entries(centre_number=centre_number, series_code=series_code):
        try:
            result = store.get_result(entry.id)
        except NotFound:
            continue
        candidate = store.get_candidate(entry.centre_number, entry.candidate_number)
        rows.append(ResultRow(entry.candidate_number, candidate.name, entry.syllabus_code,
                              result.total, result.grade))
    rows.sort(key=lambda row: (row.syllabus_code, row.candidate_number))
    return rows
