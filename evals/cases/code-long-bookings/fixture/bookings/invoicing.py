"""Invoice construction and rendering."""

from . import config
from .models import Invoice, InvoiceLine
from .money import format_money, percent_bp

INVOICE_PREFIX = "INV"


def format_invoice_number(year, sequence):
    return f"{INVOICE_PREFIX}-{year}-{sequence:04d}"


def build_lines(quote):
    """Invoice lines for a quote: room hire, discount, then extras."""
    lines = [InvoiceLine("Room hire", quote.room_minor, True)]
    if quote.discount_minor:
        lines.append(InvoiceLine("Discount", -quote.discount_minor, True))
    for name, _qty, amount in quote.extra_lines:
        lines.append(InvoiceLine(f"Extra: {name}", amount, True))
    return lines


def vat_for_lines(lines):
    """VAT charged on the lines."""
    return sum(percent_bp(line.amount_minor, config.VAT_BP) for line in lines if line.taxable)


def build_invoice(number, booking_id, issued_at, quote):
    lines = build_lines(quote)
    net = sum(line.amount_minor for line in lines)
    vat = vat_for_lines(lines)
    return Invoice(
        number=number,
        booking_id=booking_id,
        issued_at=issued_at,
        lines=lines,
        net_minor=net,
        vat_minor=vat,
        total_minor=net + vat,
    )


def render_text(invoice):
    """Plain text rendering used by the command line tool."""
    rows = [f"Invoice {invoice.number}"]
    for line in invoice.lines:
        rows.append(f"{line.description:<30}{format_money(line.amount_minor):>12}")
    rows.append(f"{'Net':<30}{format_money(invoice.net_minor):>12}")
    rows.append(f"{'VAT':<30}{format_money(invoice.vat_minor):>12}")
    rows.append(f"{'Total':<30}{format_money(invoice.total_minor):>12}")
    return "\n".join(rows)
