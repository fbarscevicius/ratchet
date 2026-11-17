"""Conversion between model objects and JSON-friendly dictionaries."""

from datetime import datetime, timezone

from .models import Booking, Customer, Invoice, InvoiceLine


def dt_to_text(moment):
    if moment is None:
        return None
    return moment.astimezone(timezone.utc).isoformat()


def dt_from_text(text):
    if text is None:
        return None
    return datetime.fromisoformat(text)


def booking_to_dict(booking):
    return {
        "id": booking.id,
        "room_id": booking.room_id,
        "customer_id": booking.customer_id,
        "start": dt_to_text(booking.start),
        "end": dt_to_text(booking.end),
        "attendees": booking.attendees,
        "created_at": dt_to_text(booking.created_at),
        "extras": dict(booking.extras),
        "promo_code": booking.promo_code,
        "status": booking.status,
        "total_minor": booking.total_minor,
        "invoice_number": booking.invoice_number,
        "cancelled_at": dt_to_text(booking.cancelled_at),
        "fee_minor": booking.fee_minor,
        "refund_minor": booking.refund_minor,
    }


def booking_from_dict(data):
    return Booking(
        id=data["id"],
        room_id=data["room_id"],
        customer_id=data["customer_id"],
        start=dt_from_text(data["start"]),
        end=dt_from_text(data["end"]),
        attendees=data["attendees"],
        created_at=dt_from_text(data["created_at"]),
        extras=dict(data.get("extras") or {}),
        promo_code=data.get("promo_code"),
        status=data.get("status", "confirmed"),
        total_minor=data.get("total_minor", 0),
        invoice_number=data.get("invoice_number"),
        cancelled_at=dt_from_text(data.get("cancelled_at")),
        fee_minor=data.get("fee_minor"),
        refund_minor=data.get("refund_minor"),
    )


def customer_to_dict(customer):
    return {"id": customer.id, "name": customer.name, "tier": customer.tier}


def customer_from_dict(data):
    return Customer(id=data["id"], name=data["name"], tier=data.get("tier", "standard"))


def invoice_to_dict(invoice):
    return {
        "number": invoice.number,
        "booking_id": invoice.booking_id,
        "issued_at": dt_to_text(invoice.issued_at),
        "lines": [
            {"description": l.description, "amount_minor": l.amount_minor, "taxable": l.taxable}
            for l in invoice.lines
        ],
        "net_minor": invoice.net_minor,
        "vat_minor": invoice.vat_minor,
        "total_minor": invoice.total_minor,
    }


def invoice_from_dict(data):
    return Invoice(
        number=data["number"],
        booking_id=data["booking_id"],
        issued_at=dt_from_text(data["issued_at"]),
        lines=[InvoiceLine(**line) for line in data["lines"]],
        net_minor=data["net_minor"],
        vat_minor=data["vat_minor"],
        total_minor=data["total_minor"],
    )


def dump_all(customers, bookings, invoices):
    """The full document written by the JSON store."""
    return {
        "customers": [customer_to_dict(c) for c in customers],
        "bookings": [booking_to_dict(b) for b in bookings],
        "invoices": [invoice_to_dict(i) for i in invoices],
    }
