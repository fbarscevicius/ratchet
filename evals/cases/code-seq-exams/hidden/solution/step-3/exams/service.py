"""The ExamBoard facade: every operation the board's staff and the centres use."""

from . import (catalogue, centres, certificates, consideration, enquiries, entries, grading, invoices, marks,
               moderation, results, series as series_mod, statistics)
from .errors import NotFound, ValidationError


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
        return grading.grade(self.store, self.today(), self.store.get_entry(entry_id))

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

    def grade_distribution(self, syllabus_code, series_code, centre_number=None):
        return statistics.grade_distribution(self.store, syllabus_code, series_code, centre_number)

    # enquiries about results
    def request_review(self, entry_id, service, component_codes=()):
        return enquiries.request(self.store, self.today(), self.store.get_entry(entry_id), service,
                                 component_codes)

    def complete_review(self, enquiry_id, marks):
        return enquiries.complete(self.store, self.today(), self.store.get_enquiry(enquiry_id), marks)

    def enquiries(self, entry_id=None):
        if entry_id is not None:
            self.store.get_entry(entry_id)
        return self.store.enquiries(entry_id)

    # moderation
    def moderation_sample(self, centre_number, series_code, syllabus_code, component_code):
        return moderation.sample(self.store, centre_number, series_code, syllabus_code, component_code)

    def record_moderation(self, centre_number, series_code, syllabus_code, component_code, moderator_marks):
        return moderation.record(self.store, self.today(), centre_number, series_code, syllabus_code,
                                 component_code, moderator_marks)

    # special consideration
    def apply_consideration(self, entry_id, reason_code):
        return consideration.apply(self.store, self.today(), self.store.get_entry(entry_id), reason_code)

    def consideration(self, entry_id):
        self.store.get_entry(entry_id)
        found = self.store.find_consideration(entry_id)
        if found is None:
            raise NotFound(f"entry {entry_id} has no special consideration")
        return found

    # certificates
    def certificate(self, centre_number, candidate_number, series_code):
        return certificates.certificate(self.store, self.today(), centre_number, candidate_number, series_code)

    def certificates(self, centre_number, candidate_number, series_code):
        return certificates.listing(self.store, centre_number, candidate_number, series_code)

    def replace_certificate(self, certificate_number):
        return certificates.replace(self.store, self.today(), certificate_number)
