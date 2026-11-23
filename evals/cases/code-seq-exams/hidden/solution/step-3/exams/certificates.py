"""Certificates. See docs/certificates.md."""

from datetime import timedelta

from . import catalogue, series as series_mod
from .errors import NotFound, ValidationError
from .models import Certificate, CertificateLine

ISSUED_AFTER_DAYS = 42


def current_lines(store, centre_number, candidate_number, series_code):
    lines = []
    for entry in store.entries(centre_number=centre_number, series_code=series_code,
                               candidate_number=candidate_number):
        if entry.status == "withdrawn":
            continue
        try:
            result = store.get_result(entry.id)
        except NotFound:
            continue
        syllabus = catalogue.syllabus(entry.syllabus_code)
        if result.grade in catalogue.grades_for(syllabus.level):
            lines.append(CertificateLine(syllabus.code, syllabus.title, syllabus.level, result.grade))
    lines.sort(key=lambda line: (line.level != "ADV", line.syllabus_code))
    return tuple(lines)


def listing(store, centre_number, candidate_number, series_code):
    store.get_candidate(centre_number, candidate_number)
    series_mod.series(series_code)
    return [c for c in store.certificates()
            if c.centre_number == centre_number and c.candidate_number == candidate_number
            and c.series_code == series_code]


def _new(store, today, candidate, series_code, lines, replacement=False):
    number = f"CERT-{store.next_sequence('certificate'):06d}"
    certificate = Certificate(number, candidate.centre_number, candidate.number, candidate.name, series_code,
                              today, lines)
    return store.add_certificate(certificate, replacement)


def certificate(store, today, centre_number, candidate_number, series_code):
    candidate = store.get_candidate(centre_number, candidate_number)
    series = series_mod.series(series_code)
    if today < series.results_on + timedelta(days=ISSUED_AFTER_DAYS):
        raise ValidationError(f"certificates for {series_code} are issued from "
                              f"{series.results_on + timedelta(days=ISSUED_AFTER_DAYS)}")
    lines = current_lines(store, centre_number, candidate_number, series_code)
    if not lines:
        raise ValidationError(f"candidate {candidate_number} has no grade to certify in {series_code}")
    issued = [c for c in listing(store, centre_number, candidate_number, series_code) if c.status == "issued"]
    if issued:
        existing = issued[-1]
        if existing.lines == lines:
            return existing
        existing.status = "cancelled"
        store.update_certificate(existing)
    return _new(store, today, candidate, series_code, lines)


def replace(store, today, certificate_number):
    old = store.get_certificate(certificate_number)
    if old.status != "issued":
        raise ValidationError(f"certificate {certificate_number} is {old.status}")
    candidate = store.get_candidate(old.centre_number, old.candidate_number)
    old.status = "replaced"
    store.update_certificate(old)
    return _new(store, today, candidate, old.series_code, old.lines, replacement=True)
