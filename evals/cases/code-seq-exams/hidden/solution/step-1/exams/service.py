"""The ExamBoard facade: every operation the board's staff and the centres use."""

from . import (catalogue, centres, entries, grading, invoices, marks, results, series as series_mod,
               statistics)
from .errors import NotFound, ValidationError
from .models import Result


class ExamBoard:
    """The examinations office. `store` holds the records, `clock` gives today's date."""

    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    def today(self):
        return self.clock.today()

    # centres and candidates
    def add_centre(self, number, name):
        return centres.new_centre(self.store, number, name)

    def register_candidate(self, centre_number, name, born_on, arrangements=()):
        return centres.new_candidate(self.store, centre_number, name, born_on, arrangements)

    def get_candidate(self, centre_number, candidate_number):
        return self.store.get_candidate(centre_number, candidate_number)

    def candidates(self, centre_number):
        self.store.get_centre(centre_number)
        return self.store.candidates(centre_number)

    # entries
    def enter(self, centre_number, candidate_number, syllabus_code, series_code):
        return entries.new_entry(self.store, self.today(), centre_number, candidate_number,
                                 syllabus_code, series_code)

    def withdraw(self, entry_id):
        return entries.withdraw(self.store, self.today(), self.store.get_entry(entry_id))

    def get_entry(self, entry_id):
        return self.store.get_entry(entry_id)

    def entries(self, centre_number, series_code):
        found = self.store.entries(centre_number=centre_number, series_code=series_code)
        return sorted(found, key=entries.sort_key)

    # marks
    def record_mark(self, entry_id, component_code, raw=None, absent=False):
        return marks.record(self.store, self.store.get_entry(entry_id), component_code, raw, absent)

    def marks(self, entry_id):
        self.store.get_entry(entry_id)
        return self.store.marks(entry_id)

    # boundaries and grades
    def set_boundaries(self, syllabus_code, series_code, boundaries):
        syllabus = catalogue.syllabus(syllabus_code)
        series_mod.series(series_code)
        checked = grading.check_boundaries(syllabus.level, boundaries, syllabus.maximum)
        self.store.set_boundaries(syllabus_code, series_code, checked)

    def boundaries(self, syllabus_code, series_code):
        return self.store.get_boundaries(syllabus_code, series_code)

    def grade_entry(self, entry_id):
        entry = self.store.get_entry(entry_id)
        if entry.status == "withdrawn":
            raise ValidationError(f"entry {entry_id} is withdrawn and cannot be graded")
        syllabus = catalogue.syllabus(entry.syllabus_code)
        recorded = marks.marks_by_component(self.store, entry_id)
        missing = grading.missing_components(syllabus, recorded)
        if missing:
            raise ValidationError(f"entry {entry_id} has no mark for {', '.join(missing)}")
        try:
            boundaries = self.store.get_boundaries(entry.syllabus_code, entry.series_code)
        except NotFound:
            raise ValidationError(f"no boundaries for {entry.syllabus_code} in {entry.series_code}") from None
        if grading.all_absent(syllabus, recorded):
            total, grade = 0, "X"
        else:
            total = grading.total_for(syllabus, recorded)
            grade = grading.grade_for(syllabus.level, boundaries, total)
        result = self.store.set_result(Result(entry.id, total, grade, self.today()))
        entry.status = "resulted"
        self.store.update_entry(entry)
        return result

    def result(self, entry_id):
        self.store.get_entry(entry_id)
        return self.store.get_result(entry_id)

    def results(self, centre_number, series_code):
        self.store.get_centre(centre_number)
        series = series_mod.series(series_code)
        if self.today() < series.results_on:
            raise ValidationError(f"results for {series_code} are released on {series.results_on}")
        return results.result_rows(self.store, centre_number, series_code)

    # invoices and statistics
    def issue_invoice(self, centre_number, series_code):
        return invoices.issue(self.store, self.today(), centre_number, series_code)

    def invoice(self, number):
        return self.store.get_invoice(number)

    def grade_distribution(self, syllabus_code, series_code):
        return statistics.grade_distribution(self.store, syllabus_code, series_code)
