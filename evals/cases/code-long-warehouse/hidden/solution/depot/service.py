"""Warehouse ties the rules together. Dates come from the injected clock."""

from datetime import date

from . import allocation, inventory, invoicing, picking, pricing, replenishment, returns, units
from .errors import ValidationError
from .models import Order, OrderLine, order_id


class Warehouse:
    """Receive, order, allocate, pick, ship, invoice and take returns."""

    def __init__(self, catalog, store, clock):
        self.catalog = catalog
        self.store = store
        self.clock = clock

    # -- stock ----------------------------------------------------------
    def receive(self, lot_code, sku, quantity, location, expires_on=None, received_on=None):
        day = received_on if received_on is not None else self.clock.today()
        return inventory.receive(self.store, self.catalog, lot_code, sku, quantity, location, day, expires_on)

    def on_hand(self, sku):
        self.catalog.get(sku)
        return inventory.on_hand(self.store, sku)

    def allocated(self, sku):
        self.catalog.get(sku)
        return inventory.allocated(self.store, sku)

    def available(self, sku):
        self.catalog.get(sku)
        return inventory.available(self.store, sku)

    def adjust(self, lot_code, counted):
        return inventory.adjust(self.store, lot_code, counted)

    def replenishment(self):
        return replenishment.suggestions(self.store, self.catalog)

    # -- orders ---------------------------------------------------------
    def _order_lines(self, lines):
        """Turn (sku, quantity) or (sku, quantity, uom) items into order lines."""
        result = []
        seen = set()
        for item in lines:
            if not isinstance(item, (tuple, list)) or len(item) not in (2, 3):
                raise ValidationError(f"an order line is (sku, quantity) or (sku, quantity, unit): {item!r}")
            sku, quantity = item[0], item[1]
            uom = units.normalise_uom(item[2] if len(item) == 3 else "EA")
            product = self.catalog.get(sku)
            if sku in seen:
                raise ValidationError(f"{sku} appears twice on the order")
            seen.add(sku)
            if product.case_only and uom != "CASE":
                raise ValidationError(f"{product.sku} is sold in full cases only")
            eaches = units.to_each(product, quantity, uom)
            result.append(OrderLine(sku=product.sku, quantity=quantity, uom=uom, eaches=eaches))
        if not result:
            raise ValidationError("an order needs at least one line")
        return result

    def place_order(self, customer_id, lines, ship_on):
        customer = self.store.get_customer(customer_id)
        today = self.clock.today()
        if not isinstance(ship_on, date):
            raise ValidationError("ship_on must be a date")
        if ship_on < today:
            raise ValidationError("ship_on is in the past")
        order = Order(
            id=order_id(self.store.next_sequence("order")),
            customer_id=customer.id,
            ship_on=ship_on,
            lines=self._order_lines(lines),
            created_on=today,
        )
        self.store.add_order(order)
        return order

    def get_order(self, order_id_):
        return self.store.get_order(order_id_)

    def allocate(self, order_id_):
        order = self.store.get_order(order_id_)
        customer = self.store.get_customer(order.customer_id)
        return allocation.allocate(self.store, order, customer)

    def release(self, order_id_):
        return allocation.release(self.store, self.store.get_order(order_id_))

    def pick_list(self, order_id_):
        return picking.pick_list(self.store, self.store.get_order(order_id_))

    def quote(self, customer_id, lines):
        customer = self.store.get_customer(customer_id)
        items = [(line.sku, line.eaches) for line in self._order_lines(lines)]
        return pricing.price(self.catalog, customer, items)

    def ship(self, order_id_):
        """Ship every open allocation of an order and invoice what went out."""
        order = self.store.get_order(order_id_)
        if order.status not in ("allocated", "partial"):
            raise ValidationError(f"order {order.id} is {order.status}, it cannot ship")
        customer = self.store.get_customer(order.customer_id)
        today = self.clock.today()
        shipped = self.store.allocations(order_id=order.id, open_only=True)
        if not shipped:
            raise ValidationError(f"order {order.id} has nothing to ship")
        for item in shipped:
            lot = self.store.get_lot(item.lot_code)
            lot.quantity -= item.quantity
            self.store.update_lot(lot)
            item.shipped = True
            order.lines[item.line_no].shipped += item.quantity
        self.store.set_allocations(order.id, self.store.allocations(order_id=order.id))
        items = [(line.sku, line.shipped) for line in order.lines if line.shipped > 0]
        priced = pricing.price(self.catalog, customer, items)
        number = invoicing.invoice_number(self.store.next_sequence("invoice"))
        invoice = invoicing.build_invoice(number, order, today, priced)
        self.store.add_invoice(invoice)
        order.status = "shipped"
        order.shipped_on = today
        order.invoice_number = number
        self.store.update_order(order)
        return invoice

    def invoice_for(self, order_id_):
        return self.store.invoice_for_order(order_id_)

    # -- returns --------------------------------------------------------
    def return_goods(self, order_id_, lot_code, quantity, faulty=False):
        order = self.store.get_order(order_id_)
        customer = self.store.get_customer(order.customer_id)
        invoice = self.store.invoice_for_order(order.id) if order.invoice_number else None
        return returns.return_goods(
            self.store, self.catalog, order, customer, invoice, lot_code, quantity, faulty,
            self.clock.today(),
        )

    def credit_notes(self, order_id_=None):
        return self.store.credit_notes(order_id_)
