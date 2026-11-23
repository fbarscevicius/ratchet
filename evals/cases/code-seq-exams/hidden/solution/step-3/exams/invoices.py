"""Invoices for centres. See docs/invoices.md."""

from . import entries as entries_mod, fees, series as series_mod
from .models import Invoice, InvoiceLine
from .money import round_half_even


def entry_lines(entry, series):
    """The invoice lines of one entry."""
    if entry.status == "withdrawn" and entry.withdrawn_on <= series.entry_deadline:
        return []
    amount = fees.entry_fee(entry.syllabus_code)
    if entry.status == "withdrawn" and entry.withdrawn_on <= series.late_deadline:
        amount = round_half_even(amount, 2)
    lines = [InvoiceLine(entry.id, fees.entry_fee_code(entry.syllabus_code),
                         fees.syllabus_title(entry.syllabus_code), amount)]
    extra = fees.surcharge(entry.fee_band, entry.syllabus_code)
    if extra is not None:
        code, description, amount = extra
        lines.append(InvoiceLine(entry.id, code, description, amount))
    return lines


def invoice_lines(store, centre_number, series_code):
    series = series_mod.series(series_code)
    found = sorted(store.entries(centre_number=centre_number, series_code=series_code),
                   key=entries_mod.sort_key)
    lines = []
    for entry in found:
        lines.extend(entry_lines(entry, series))
    ids = {entry.id for entry in found}
    for enquiry in store.enquiries():
        if enquiry.entry_id in ids and not enquiry.fee_waived:
            lines.append(InvoiceLine(enquiry.entry_id, enquiry.service, fees.SERVICES[enquiry.service][0],
                                     enquiry.fee_pence))
    for certificate in store.certificates():
        if (certificate.centre_number == centre_number and certificate.series_code == series_code
                and store.is_replacement(certificate.number)):
            lines.append(InvoiceLine(None, "CERTR", "Replacement certificate", fees.REPLACEMENT_CERTIFICATE))
    return lines


def issue(store, today, centre_number, series_code):
    store.get_centre(centre_number)
    series_mod.series(series_code)
    lines = tuple(invoice_lines(store, centre_number, series_code))
    number = f"INV-{store.next_sequence('invoice'):06d}"
    invoice = Invoice(number, centre_number, series_code, today, lines,
                      sum(line.amount_pence for line in lines))
    return store.add_invoice(invoice)
