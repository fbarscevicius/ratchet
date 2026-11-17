"""Stores. InMemoryStore keeps everything in dictionaries, JsonStore adds a file."""

import json
import os

from . import serialization as ser
from .errors import NotFound, StorageError


class InMemoryStore:
    """Holds customers, bookings, invoices and sequence counters."""

    def __init__(self):
        self._bookings = {}
        self._customers = {}
        self._invoices = {}
        self._sequences = {}

    def add_customer(self, customer):
        self._customers[customer.id] = customer
        self._changed()

    def get_customer(self, customer_id):
        try:
            return self._customers[customer_id]
        except KeyError:
            raise NotFound(f"no such customer: {customer_id}")

    def add_booking(self, booking):
        self._bookings[booking.id] = booking
        self._changed()

    def update_booking(self, booking):
        if booking.id not in self._bookings:
            raise NotFound(f"no such booking: {booking.id}")
        self._bookings[booking.id] = booking
        self._changed()

    def get_booking(self, booking_id):
        try:
            return self._bookings[booking_id]
        except KeyError:
            raise NotFound(f"no such booking: {booking_id}")

    def all_bookings(self):
        return list(self._bookings.values())

    def bookings_for_room(self, room_id):
        return [b for b in self._bookings.values() if b.room_id == room_id]

    def customers(self):
        return list(self._customers.values())

    def bookings_for_customer(self, customer_id):
        return [b for b in self._bookings.values() if b.customer_id == customer_id]

    def invoices(self):
        return list(self._invoices.values())

    def add_invoice(self, invoice):
        self._invoices[invoice.booking_id] = invoice
        self._changed()

    def get_invoice(self, booking_id):
        try:
            return self._invoices[booking_id]
        except KeyError:
            raise NotFound(f"no invoice for booking: {booking_id}")

    def next_sequence(self, name):
        """Return 1, 2, 3 ... for each call with the same name."""
        value = self._sequences.get(name, 0) + 1
        self._sequences[name] = value
        self._changed()
        return value

    def _changed(self):
        """Hook for subclasses that persist."""


class JsonStore(InMemoryStore):
    """An InMemoryStore that saves to a JSON file after every change."""

    def __init__(self, path):
        super().__init__()
        self._path = os.fspath(path)
        self._loading = False
        if os.path.exists(self._path):
            self._load()

    def _load(self):
        self._loading = True
        try:
            with open(self._path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            for item in data.get("customers", []):
                self._customers[item["id"]] = ser.customer_from_dict(item)
            for item in data.get("bookings", []):
                self._bookings[item["id"]] = ser.booking_from_dict(item)
            for item in data.get("invoices", []):
                invoice = ser.invoice_from_dict(item)
                self._invoices[invoice.booking_id] = invoice
            self._sequences = {k: int(v) for k, v in data.get("sequences", {}).items()}
        except (OSError, ValueError, KeyError) as exc:
            raise StorageError(f"cannot read {self._path}: {exc}")
        finally:
            self._loading = False

    def _changed(self):
        if self._loading:
            return
        data = ser.dump_all(
            self._customers.values(), self._bookings.values(), self._invoices.values()
        )
        data["sequences"] = dict(self._sequences)
        tmp = self._path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=2, sort_keys=True)
            os.replace(tmp, self._path)
        except OSError as exc:
            raise StorageError(f"cannot write {self._path}: {exc}")


def export_rows(store):
    """Flat rows (lists of strings) for a spreadsheet export of all bookings."""
    rows = [["id", "room", "customer", "start", "end", "status", "total_minor"]]
    for booking in sorted(store.all_bookings(), key=lambda b: (b.start, b.id)):
        rows.append(
            [
                booking.id,
                booking.room_id,
                booking.customer_id,
                booking.start.isoformat(),
                booking.end.isoformat(),
                booking.status,
                str(booking.total_minor),
            ]
        )
    return rows
