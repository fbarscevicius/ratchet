"""Turning the records of a store into JSON data and back."""

from datetime import date

from .errors import StorageError
from .models import (Candidate, Centre, Certificate, CertificateLine, Consideration, Enquiry, Entry, Invoice,
                     InvoiceLine, Mark, Moderation, Result)

VERSION = 1


def _day(value):
    return value.isoformat() if value is not None else None


def _parse_day(text):
    return date.fromisoformat(text) if text is not None else None


def centre_to_dict(centre):
    return {"number": centre.number, "name": centre.name}


def centre_from_dict(data):
    return Centre(data["number"], data["name"])


def candidate_to_dict(candidate):
    return {"centre_number": candidate.centre_number, "number": candidate.number, "name": candidate.name,
            "born_on": _day(candidate.born_on), "arrangements": list(candidate.arrangements)}


def candidate_from_dict(data):
    return Candidate(data["centre_number"], data["number"], data["name"], _parse_day(data["born_on"]),
                     tuple(data.get("arrangements", ())))


def entry_to_dict(entry):
    return {"id": entry.id, "centre_number": entry.centre_number, "candidate_number": entry.candidate_number,
            "syllabus_code": entry.syllabus_code, "series_code": entry.series_code,
            "entered_on": _day(entry.entered_on), "fee_band": entry.fee_band, "status": entry.status,
            "withdrawn_on": _day(entry.withdrawn_on)}


def entry_from_dict(data):
    return Entry(data["id"], data["centre_number"], data["candidate_number"], data["syllabus_code"],
                 data["series_code"], _parse_day(data["entered_on"]), data["fee_band"], data["status"],
                 _parse_day(data.get("withdrawn_on")))


def mark_to_dict(mark):
    return {"entry_id": mark.entry_id, "component_code": mark.component_code, "raw": mark.raw,
            "absent": mark.absent, "centre_raw": mark.centre_raw}


def mark_from_dict(data):
    return Mark(data["entry_id"], data["component_code"], data["raw"], data["absent"], data.get("centre_raw"))


def result_to_dict(result):
    return {"entry_id": result.entry_id, "total": result.total, "grade": result.grade,
            "graded_on": _day(result.graded_on)}


def result_from_dict(data):
    return Result(data["entry_id"], data["total"], data["grade"], _parse_day(data["graded_on"]))


def invoice_to_dict(invoice):
    return {"number": invoice.number, "centre_number": invoice.centre_number,
            "series_code": invoice.series_code, "issued_on": _day(invoice.issued_on),
            "lines": [{"entry_id": l.entry_id, "code": l.code, "description": l.description,
                       "amount_pence": l.amount_pence} for l in invoice.lines],
            "total_pence": invoice.total_pence}


def invoice_from_dict(data):
    lines = tuple(InvoiceLine(l["entry_id"], l["code"], l["description"], l["amount_pence"])
                  for l in data["lines"])
    return Invoice(data["number"], data["centre_number"], data["series_code"],
                   _parse_day(data["issued_on"]), lines, data["total_pence"])


def enquiry_to_dict(enquiry):
    return {"id": enquiry.id, "entry_id": enquiry.entry_id, "service": enquiry.service,
            "component_codes": list(enquiry.component_codes), "requested_on": _day(enquiry.requested_on),
            "fee_pence": enquiry.fee_pence, "old_grade": enquiry.old_grade, "status": enquiry.status,
            "new_grade": enquiry.new_grade, "fee_waived": enquiry.fee_waived,
            "completed_on": _day(enquiry.completed_on)}


def enquiry_from_dict(data):
    return Enquiry(data["id"], data["entry_id"], data["service"], tuple(data["component_codes"]),
                   _parse_day(data["requested_on"]), data["fee_pence"], data["old_grade"], data["status"],
                   data["new_grade"], data["fee_waived"], _parse_day(data["completed_on"]))


def moderation_to_dict(moderation):
    return {"centre_number": moderation.centre_number, "series_code": moderation.series_code,
            "syllabus_code": moderation.syllabus_code, "component_code": moderation.component_code,
            "sample": list(moderation.sample), "adjustment": moderation.adjustment,
            "moderated_on": _day(moderation.moderated_on)}


def moderation_from_dict(data):
    return Moderation(data["centre_number"], data["series_code"], data["syllabus_code"],
                      data["component_code"], tuple(data["sample"]), data["adjustment"],
                      _parse_day(data["moderated_on"]))


def consideration_to_dict(consideration):
    return {"entry_id": consideration.entry_id, "reason_code": consideration.reason_code,
            "percent": consideration.percent, "granted_on": _day(consideration.granted_on)}


def consideration_from_dict(data):
    return Consideration(data["entry_id"], data["reason_code"], data["percent"], _parse_day(data["granted_on"]))


def certificate_to_dict(certificate, replacement):
    return {"number": certificate.number, "centre_number": certificate.centre_number,
            "candidate_number": certificate.candidate_number, "name": certificate.name,
            "series_code": certificate.series_code, "issued_on": _day(certificate.issued_on),
            "lines": [[l.syllabus_code, l.title, l.level, l.grade] for l in certificate.lines],
            "status": certificate.status, "replacement": replacement}


def certificate_from_dict(data):
    return Certificate(data["number"], data["centre_number"], data["candidate_number"], data["name"],
                       data["series_code"], _parse_day(data["issued_on"]),
                       tuple(CertificateLine(*line) for line in data["lines"]), data["status"])


def dump_store(store):
    """Every record of an InMemoryStore as JSON data."""
    return {
        "version": VERSION,
        "centres": [centre_to_dict(c) for c in store.centres()],
        "candidates": [candidate_to_dict(c) for c in store.candidates()],
        "entries": [entry_to_dict(e) for e in store.entries()],
        "marks": [mark_to_dict(m) for m in store._marks.values()],
        "results": [result_to_dict(r) for r in store.results()],
        "boundaries": [{"syllabus_code": s, "series_code": c, "boundaries": dict(b)}
                       for (s, c), b in sorted(store._boundaries.items())],
        "invoices": [invoice_to_dict(i) for i in store.invoices()],
        "enquiries": [enquiry_to_dict(q) for q in store.enquiries()],
        "moderations": [moderation_to_dict(m) for m in store.moderations()],
        "considerations": [consideration_to_dict(c) for c in store.considerations()],
        "certificates": [certificate_to_dict(c, store.is_replacement(c.number)) for c in store.certificates()],
        "sequences": dict(store._sequences),
    }


def load_store(store, data):
    """Fill an empty store from JSON data. Raises StorageError for data that is not a store."""
    if not isinstance(data, dict) or data.get("version") != VERSION:
        raise StorageError("not an exams store")
    try:
        for item in data.get("centres", []):
            store.add_centre(centre_from_dict(item))
        for item in data.get("candidates", []):
            store.add_candidate(candidate_from_dict(item))
        for item in data.get("entries", []):
            store.add_entry(entry_from_dict(item))
        for item in data.get("marks", []):
            store.set_mark(mark_from_dict(item))
        for item in data.get("results", []):
            store.set_result(result_from_dict(item))
        for item in data.get("boundaries", []):
            store.set_boundaries(item["syllabus_code"], item["series_code"],
                                 {str(k): int(v) for k, v in item["boundaries"].items()})
        for item in data.get("invoices", []):
            store.add_invoice(invoice_from_dict(item))
        for item in data.get("enquiries", []):
            store.add_enquiry(enquiry_from_dict(item))
        for item in data.get("moderations", []):
            store.add_moderation(moderation_from_dict(item))
        for item in data.get("considerations", []):
            store.set_consideration(consideration_from_dict(item))
        for item in data.get("certificates", []):
            store.add_certificate(certificate_from_dict(item), item.get("replacement", False))
        store._sequences.update({str(k): int(v) for k, v in data.get("sequences", {}).items()})
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise StorageError(f"store data is damaged: {exc}") from None
