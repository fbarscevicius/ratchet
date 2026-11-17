"""Stores keep customers, lots, orders, allocations, invoices and credit notes."""

import json
import os
import tempfile

from . import serialization as ser
from .errors import NotFound, StorageError, ValidationError


class InMemoryStore:
    """Keeps everything in dictionaries. Records are stored as given."""

    def __init__(self):
        self._customers = {}
        self._lots = {}
        self._orders = {}
        self._allocations = []
        self._invoices = {}
        self._credit_notes = []
        self._sequences = {}

    # -- customers ------------------------------------------------------
    def add_customer(self, customer):
        if customer.id in self._customers:
            raise ValidationError(f"duplicate customer {customer.id}")
        self._customers[customer.id] = customer
        self._changed()

    def get_customer(self, customer_id):
        try:
            return self._customers[customer_id]
        except KeyError:
            raise NotFound(f"no customer {customer_id!r}") from None

    def customers(self):
        return [self._customers[key] for key in sorted(self._customers)]

    # -- lots -----------------------------------------------------------
    def add_lot(self, lot):
        if lot.lot_code in self._lots:
            raise ValidationError(f"lot code {lot.lot_code} is already used")
        self._lots[lot.lot_code] = lot
        self._changed()

    def get_lot(self, lot_code):
        try:
            return self._lots[lot_code]
        except KeyError:
            raise NotFound(f"no lot {lot_code!r}") from None

    def has_lot(self, lot_code):
        return lot_code in self._lots

    def update_lot(self, lot):
        if lot.lot_code not in self._lots:
            raise NotFound(f"no lot {lot.lot_code!r}")
        self._lots[lot.lot_code] = lot
        self._changed()

    def lots(self, sku=None):
        """Lots sorted by lot code, optionally for one sku."""
        found = [lot for lot in self._lots.values() if sku is None or lot.sku == sku]
        return sorted(found, key=lambda lot: lot.lot_code)

    # -- orders ---------------------------------------------------------
    def add_order(self, order):
        if order.id in self._orders:
            raise ValidationError(f"duplicate order {order.id}")
        self._orders[order.id] = order
        self._changed()

    def get_order(self, order_id):
        try:
            return self._orders[order_id]
        except KeyError:
            raise NotFound(f"no order {order_id!r}") from None

    def update_order(self, order):
        if order.id not in self._orders:
            raise NotFound(f"no order {order.id!r}")
        self._orders[order.id] = order
        self._changed()

    def orders(self):
        return [self._orders[key] for key in sorted(self._orders)]

    # -- allocations ----------------------------------------------------
    def add_allocation(self, allocation):
        self._allocations.append(allocation)
        self._changed()

    def allocations(self, order_id=None, lot_code=None, open_only=False):
        return [
            a for a in self._allocations
            if (order_id is None or a.order_id == order_id)
            and (lot_code is None or a.lot_code == lot_code)
            and not (open_only and a.shipped)
        ]

    def set_allocations(self, order_id, allocations):
        """Replace every allocation of one order."""
        self._allocations = [a for a in self._allocations if a.order_id != order_id]
        self._allocations.extend(allocations)
        self._changed()

    # -- invoices and credit notes -------------------------------------
    def add_invoice(self, invoice):
        if invoice.number in self._invoices:
            raise ValidationError(f"duplicate invoice {invoice.number}")
        self._invoices[invoice.number] = invoice
        self._changed()

    def get_invoice(self, number):
        try:
            return self._invoices[number]
        except KeyError:
            raise NotFound(f"no invoice {number!r}") from None

    def invoice_for_order(self, order_id):
        for invoice in self._invoices.values():
            if invoice.order_id == order_id:
                return invoice
        raise NotFound(f"no invoice for order {order_id!r}")

    def add_credit_note(self, note):
        self._credit_notes.append(note)
        self._changed()

    def credit_notes(self, order_id=None):
        return [n for n in self._credit_notes if order_id is None or n.order_id == order_id]

    # -- sequences ------------------------------------------------------
    def next_sequence(self, name):
        value = self._sequences.get(name, 0) + 1
        self._sequences[name] = value
        self._changed()
        return value

    def _changed(self):
        """Hook for stores that persist."""


class JsonStore(InMemoryStore):
    """An InMemoryStore saved to one JSON file after every change."""

    def __init__(self, path):
        self._loading = True
        super().__init__()
        self.path = path
        if os.path.exists(path):
            self._load()
        self._loading = False

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as handle:
                data = json.load(handle)
            for item in data.get("customers", []):
                customer = ser.customer_from_dict(item)
                self._customers[customer.id] = customer
            for item in data.get("lots", []):
                lot = ser.lot_from_dict(item)
                self._lots[lot.lot_code] = lot
            for item in data.get("orders", []):
                order = ser.order_from_dict(item)
                self._orders[order.id] = order
            self._allocations = [ser.allocation_from_dict(item) for item in data.get("allocations", [])]
            for item in data.get("invoices", []):
                invoice = ser.invoice_from_dict(item)
                self._invoices[invoice.number] = invoice
            self._credit_notes = [ser.credit_note_from_dict(item) for item in data.get("credit_notes", [])]
            self._sequences = {str(k): int(v) for k, v in data.get("sequences", {}).items()}
        except StorageError:
            raise
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise StorageError(f"cannot read store {self.path}: {exc}") from None

    def _dump(self):
        return {
            "customers": [ser.customer_to_dict(c) for c in self.customers()],
            "lots": [ser.lot_to_dict(lot) for lot in self.lots()],
            "orders": [ser.order_to_dict(o) for o in self.orders()],
            "allocations": [ser.allocation_to_dict(a) for a in self._allocations],
            "invoices": [ser.invoice_to_dict(i) for i in self._invoices.values()],
            "credit_notes": [ser.credit_note_to_dict(n) for n in self._credit_notes],
            "sequences": dict(self._sequences),
        }

    def _changed(self):
        if getattr(self, "_loading", False):
            return
        folder = os.path.dirname(os.path.abspath(self.path))
        try:
            handle, temp = tempfile.mkstemp(dir=folder, suffix=".tmp")
            with os.fdopen(handle, "w", encoding="utf-8") as out:
                json.dump(self._dump(), out, indent=1, sort_keys=True)
            os.replace(temp, self.path)
        except OSError as exc:
            raise StorageError(f"cannot write store {self.path}: {exc}") from None

    def save(self):
        """Write the file now. Writes also happen after every change."""
        self._changed()
