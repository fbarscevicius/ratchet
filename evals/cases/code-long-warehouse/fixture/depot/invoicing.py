"""Invoice and credit note numbers and records."""

from .models import Invoice


def invoice_number(sequence):
    return f"INV-{sequence:06d}"


def credit_note_number(sequence):
    return f"CN-{sequence:06d}"


def build_invoice(number, order, issued_on, priced):
    """An invoice for an order from a priced body."""
    return Invoice(
        number=number,
        order_id=order.id,
        issued_on=issued_on,
        lines=priced.lines,
        goods_cents=priced.goods_cents,
        charge_cents=priced.charge_cents,
        tax_cents=priced.tax_cents,
        total_cents=priced.total_cents,
    )


def invoice_line_for(invoice, sku):
    """The invoice line for a sku, or None."""
    for line in invoice.lines:
        if line.sku == sku:
            return line
    return None


def invoice_text(invoice, format_cents):
    """Plain text rendering of an invoice."""
    rows = [f"Invoice {invoice.number} for order {invoice.order_id}, {invoice.issued_on.isoformat()}"]
    for line in invoice.lines:
        rows.append(f"  {line.sku:<8} x{line.eaches:<5} {format_cents(line.net_cents):>12}")
    rows.append(f"  {'Goods':<15} {format_cents(invoice.goods_cents):>12}")
    if invoice.charge_cents:
        rows.append(f"  {'Charge':<15} {format_cents(invoice.charge_cents):>12}")
    rows.append(f"  {'Tax':<15} {format_cents(invoice.tax_cents):>12}")
    rows.append(f"  {'Total':<15} {format_cents(invoice.total_cents):>12}")
    return "\n".join(rows) + "\n"
