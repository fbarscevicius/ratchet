"""Customer returns and credit notes. See docs/returns.md."""

from . import config
from .errors import ReturnRefused, ValidationError
from .invoicing import credit_note_number
from .models import CreditNote
from .money import percent_bp
from .units import check_quantity


def shipped_from_lot(store, order_id, lot_code):
    """Eaches of a lot that went out on an order."""
    return sum(a.quantity for a in store.allocations(order_id=order_id, lot_code=lot_code) if a.shipped)


def returned_from_lot(store, order_id, lot_code):
    """Eaches of a lot already returned against an order."""
    return sum(n.quantity for n in store.credit_notes(order_id) if n.lot_code == lot_code)


def check_window(order, today):
    """Refuse a return that comes in after the return window."""
    days = (today - order.shipped_on).days
    if days > config.RETURN_WINDOW_DAYS:
        raise ReturnRefused(
            f"order {order.id} shipped {days} days ago, returns close after {config.RETURN_WINDOW_DAYS}"
        )
    return days


def restock_fee_bp(customer):
    """The restocking fee rate for a customer, in basis points."""
    if customer.restock_fee_bp is not None:
        return customer.restock_fee_bp
    return config.RESTOCK_FEE_BP


def credit_value(product, invoice, quantity):
    """What the returned eaches are worth to the customer."""
    return product.unit_price_cents * quantity


def restock(store, lot, quantity):
    """Put returned eaches back into the lot they came from."""
    lot.quantity += quantity
    store.update_lot(lot)


def return_goods(store, catalog, order, customer, invoice, lot_code, quantity, faulty, today):
    """Accept a return against a shipped order and issue a credit note."""
    if order.status != "shipped":
        raise ValidationError(f"order {order.id} has not shipped")
    check_quantity(quantity)
    check_window(order, today)
    lot = store.get_lot(lot_code)
    shipped = shipped_from_lot(store, order.id, lot.lot_code)
    if shipped == 0:
        raise ValidationError(f"lot {lot.lot_code} was not shipped on order {order.id}")
    returnable = shipped - returned_from_lot(store, order.id, lot.lot_code)
    if quantity > returnable:
        raise ValidationError(f"only {returnable} eaches of {lot.lot_code} can be returned on {order.id}")
    product = catalog.get(lot.sku)
    value = credit_value(product, invoice, quantity)
    fee = 0 if faulty else percent_bp(value, restock_fee_bp(customer))
    restock(store, lot, quantity)
    note = CreditNote(
        number=credit_note_number(store.next_sequence("credit_note")),
        order_id=order.id,
        lot_code=lot.lot_code,
        sku=lot.sku,
        quantity=quantity,
        value_cents=value,
        fee_cents=fee,
        credit_cents=value - fee,
        faulty=bool(faulty),
        issued_on=today,
    )
    store.add_credit_note(note)
    return note
