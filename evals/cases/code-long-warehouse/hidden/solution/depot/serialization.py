"""Plain dict forms of the records, for the JSON store."""

from datetime import date

from .errors import StorageError
from .models import (
    Allocation,
    CreditNote,
    Customer,
    Invoice,
    Lot,
    Order,
    OrderLine,
    PricedLine,
)


def date_out(value):
    return value.isoformat() if value is not None else None


def date_in(value):
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise StorageError(f"bad date in store: {value!r}") from None


def customer_to_dict(customer):
    return {
        "id": customer.id,
        "name": customer.name,
        "discount_bp": customer.discount_bp,
        "min_life_days": customer.min_life_days,
        "ship_complete": customer.ship_complete,
        "export": customer.export,
        "restock_fee_bp": customer.restock_fee_bp,
    }


def customer_from_dict(data):
    return Customer(**data)


def lot_to_dict(lot):
    return {
        "lot_code": lot.lot_code,
        "sku": lot.sku,
        "location": lot.location,
        "quantity": lot.quantity,
        "received_on": date_out(lot.received_on),
        "expires_on": date_out(lot.expires_on),
    }


def lot_from_dict(data):
    return Lot(
        lot_code=data["lot_code"],
        sku=data["sku"],
        location=data["location"],
        quantity=data["quantity"],
        received_on=date_in(data["received_on"]),
        expires_on=date_in(data.get("expires_on")),
    )


def line_to_dict(line):
    return {
        "sku": line.sku,
        "quantity": line.quantity,
        "uom": line.uom,
        "eaches": line.eaches,
        "allocated": line.allocated,
        "shipped": line.shipped,
        "backordered": line.backordered,
    }


def line_from_dict(data):
    return OrderLine(
        sku=data["sku"],
        quantity=data["quantity"],
        uom=data.get("uom", "EA"),
        eaches=data["eaches"],
        allocated=data["allocated"],
        shipped=data["shipped"],
        backordered=data.get("backordered", 0),
    )


def order_to_dict(order):
    return {
        "id": order.id,
        "customer_id": order.customer_id,
        "ship_on": date_out(order.ship_on),
        "lines": [line_to_dict(line) for line in order.lines],
        "status": order.status,
        "created_on": date_out(order.created_on),
        "shipped_on": date_out(order.shipped_on),
        "invoice_number": order.invoice_number,
    }


def order_from_dict(data):
    return Order(
        id=data["id"],
        customer_id=data["customer_id"],
        ship_on=date_in(data["ship_on"]),
        lines=[line_from_dict(item) for item in data["lines"]],
        status=data["status"],
        created_on=date_in(data.get("created_on")),
        shipped_on=date_in(data.get("shipped_on")),
        invoice_number=data.get("invoice_number"),
    )


def allocation_to_dict(allocation):
    return {
        "order_id": allocation.order_id,
        "line_no": allocation.line_no,
        "sku": allocation.sku,
        "lot_code": allocation.lot_code,
        "quantity": allocation.quantity,
        "shipped": allocation.shipped,
    }


def allocation_from_dict(data):
    return Allocation(**data)


def priced_line_to_dict(line):
    return {
        "sku": line.sku,
        "eaches": line.eaches,
        "gross_cents": line.gross_cents,
        "discount_cents": line.discount_cents,
        "net_cents": line.net_cents,
        "tax_class": line.tax_class,
    }


def invoice_to_dict(invoice):
    return {
        "number": invoice.number,
        "order_id": invoice.order_id,
        "issued_on": date_out(invoice.issued_on),
        "lines": [priced_line_to_dict(line) for line in invoice.lines],
        "goods_cents": invoice.goods_cents,
        "charge_cents": invoice.charge_cents,
        "tax_cents": invoice.tax_cents,
        "total_cents": invoice.total_cents,
    }


def invoice_from_dict(data):
    return Invoice(
        number=data["number"],
        order_id=data["order_id"],
        issued_on=date_in(data["issued_on"]),
        lines=tuple(PricedLine(**item) for item in data["lines"]),
        goods_cents=data["goods_cents"],
        charge_cents=data["charge_cents"],
        tax_cents=data["tax_cents"],
        total_cents=data["total_cents"],
    )


def credit_note_to_dict(note):
    data = dict(note.__dict__)
    data["issued_on"] = date_out(note.issued_on)
    return data


def credit_note_from_dict(data):
    values = dict(data)
    values["issued_on"] = date_in(values["issued_on"])
    return CreditNote(**values)
