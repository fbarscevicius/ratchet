"""Stores. InMemoryStore keeps records in memory; JsonStore also writes them to a file after every change."""

import copy
import json
import os

from . import serialization
from .errors import NotFound, StorageError, ValidationError


class InMemoryStore:
    """Holds the board's records. Returns copies, never live records."""

    def __init__(self):
        self._centres = {}
        self._candidates = {}
        self._entries = {}
        self._marks = {}
        self._boundaries = {}
        self._results = {}
        self._invoices = {}
        self._enquiries = {}
        self._moderations = {}
        self._considerations = {}
        self._certificates = {}
        self._replacements = set()
        self._sequences = {}

    def _changed(self):
        """Called after every change. JsonStore writes its file here."""

    # centres
    def add_centre(self, centre):
        if centre.number in self._centres:
            raise ValidationError(f"centre exists: {centre.number}")
        self._centres[centre.number] = centre
        self._changed()
        return centre

    def get_centre(self, number):
        try:
            return self._centres[number]
        except KeyError:
            raise NotFound(f"no centre {number!r}") from None

    def centres(self):
        return [self._centres[key] for key in sorted(self._centres)]

    # candidates
    def add_candidate(self, candidate):
        key = (candidate.centre_number, candidate.number)
        if key in self._candidates:
            raise ValidationError(f"candidate exists: {candidate.centre_number}/{candidate.number}")
        self._candidates[key] = candidate
        self._changed()
        return candidate

    def get_candidate(self, centre_number, number):
        try:
            return self._candidates[(centre_number, number)]
        except KeyError:
            raise NotFound(f"no candidate {number!r} at centre {centre_number!r}") from None

    def candidates(self, centre_number=None):
        return [self._candidates[key] for key in sorted(self._candidates)
                if centre_number is None or key[0] == centre_number]

    # entries
    def add_entry(self, entry):
        if entry.id in self._entries:
            raise ValidationError(f"entry exists: {entry.id}")
        self._entries[entry.id] = copy.copy(entry)
        self._changed()
        return copy.copy(entry)

    def get_entry(self, entry_id):
        try:
            return copy.copy(self._entries[entry_id])
        except KeyError:
            raise NotFound(f"no entry {entry_id!r}") from None

    def update_entry(self, entry):
        if entry.id not in self._entries:
            raise NotFound(f"no entry {entry.id!r}")
        self._entries[entry.id] = copy.copy(entry)
        self._changed()
        return copy.copy(entry)

    def entries(self, centre_number=None, series_code=None, candidate_number=None):
        return [copy.copy(self._entries[key]) for key in sorted(self._entries)
                if (centre_number is None or self._entries[key].centre_number == centre_number)
                and (series_code is None or self._entries[key].series_code == series_code)
                and (candidate_number is None or self._entries[key].candidate_number == candidate_number)]

    # marks
    def set_mark(self, mark):
        self._marks[(mark.entry_id, mark.component_code)] = copy.copy(mark)
        self._changed()
        return copy.copy(mark)

    def get_mark(self, entry_id, component_code):
        mark = self._marks.get((entry_id, component_code))
        return copy.copy(mark) if mark is not None else None

    def marks(self, entry_id):
        return [copy.copy(self._marks[key]) for key in sorted(self._marks) if key[0] == entry_id]

    # grade boundaries
    def set_boundaries(self, syllabus_code, series_code, boundaries):
        self._boundaries[(syllabus_code, series_code)] = dict(boundaries)
        self._changed()

    def get_boundaries(self, syllabus_code, series_code):
        try:
            return dict(self._boundaries[(syllabus_code, series_code)])
        except KeyError:
            raise NotFound(f"no boundaries for {syllabus_code} in {series_code}") from None

    # results
    def set_result(self, result):
        self._results[result.entry_id] = result
        self._changed()
        return result

    def get_result(self, entry_id):
        try:
            return self._results[entry_id]
        except KeyError:
            raise NotFound(f"no result for entry {entry_id!r}") from None

    def results(self):
        return [self._results[key] for key in sorted(self._results)]

    # invoices
    def add_invoice(self, invoice):
        if invoice.number in self._invoices:
            raise ValidationError(f"invoice exists: {invoice.number}")
        self._invoices[invoice.number] = invoice
        self._changed()
        return invoice

    def get_invoice(self, number):
        try:
            return self._invoices[number]
        except KeyError:
            raise NotFound(f"no invoice {number!r}") from None

    def invoices(self):
        return [self._invoices[key] for key in sorted(self._invoices)]

    # enquiries
    def add_enquiry(self, enquiry):
        if enquiry.id in self._enquiries:
            raise ValidationError(f"enquiry exists: {enquiry.id}")
        self._enquiries[enquiry.id] = copy.copy(enquiry)
        self._changed()
        return copy.copy(enquiry)

    def get_enquiry(self, enquiry_id):
        try:
            return copy.copy(self._enquiries[enquiry_id])
        except KeyError:
            raise NotFound(f"no enquiry {enquiry_id!r}") from None

    def update_enquiry(self, enquiry):
        if enquiry.id not in self._enquiries:
            raise NotFound(f"no enquiry {enquiry.id!r}")
        self._enquiries[enquiry.id] = copy.copy(enquiry)
        self._changed()
        return copy.copy(enquiry)

    def enquiries(self, entry_id=None):
        return [copy.copy(self._enquiries[key]) for key in sorted(self._enquiries)
                if entry_id is None or self._enquiries[key].entry_id == entry_id]

    # moderations
    def add_moderation(self, moderation):
        key = (moderation.centre_number, moderation.series_code, moderation.syllabus_code,
               moderation.component_code)
        if key in self._moderations:
            raise ValidationError("moderation unit already moderated")
        self._moderations[key] = moderation
        self._changed()
        return moderation

    def find_moderation(self, centre_number, series_code, syllabus_code, component_code):
        return self._moderations.get((centre_number, series_code, syllabus_code, component_code))

    def moderations(self):
        return [self._moderations[key] for key in sorted(self._moderations)]

    # considerations
    def set_consideration(self, consideration):
        self._considerations[consideration.entry_id] = consideration
        self._changed()
        return consideration

    def find_consideration(self, entry_id):
        return self._considerations.get(entry_id)

    def considerations(self):
        return [self._considerations[key] for key in sorted(self._considerations)]

    # certificates
    def add_certificate(self, certificate, replacement=False):
        if certificate.number in self._certificates:
            raise ValidationError(f"certificate exists: {certificate.number}")
        self._certificates[certificate.number] = copy.copy(certificate)
        if replacement:
            self._replacements.add(certificate.number)
        self._changed()
        return copy.copy(certificate)

    def get_certificate(self, number):
        try:
            return copy.copy(self._certificates[number])
        except KeyError:
            raise NotFound(f"no certificate {number!r}") from None

    def update_certificate(self, certificate):
        if certificate.number not in self._certificates:
            raise NotFound(f"no certificate {certificate.number!r}")
        self._certificates[certificate.number] = copy.copy(certificate)
        self._changed()
        return copy.copy(certificate)

    def certificates(self):
        return [copy.copy(self._certificates[key]) for key in sorted(self._certificates)]

    def is_replacement(self, number):
        return number in self._replacements

    # sequences
    def next_sequence(self, name):
        self._sequences[name] = self._sequences.get(name, 0) + 1
        self._changed()
        return self._sequences[name]


class JsonStore(InMemoryStore):
    """An InMemoryStore that keeps its records in a JSON file."""

    def __init__(self, path):
        super().__init__()
        self.path = os.fspath(path)
        self._loading = True
        try:
            if os.path.exists(self.path):
                try:
                    with open(self.path, encoding="utf-8") as handle:
                        data = json.load(handle)
                except (OSError, ValueError) as exc:
                    raise StorageError(f"cannot read store {self.path}: {exc}") from None
                serialization.load_store(self, data)
        finally:
            self._loading = False

    def _changed(self):
        if self._loading:
            return
        data = serialization.dump_store(self)
        temporary = self.path + ".tmp"
        try:
            with open(temporary, "w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=1, sort_keys=True)
            os.replace(temporary, self.path)
        except OSError as exc:
            raise StorageError(f"cannot write store {self.path}: {exc}") from None
