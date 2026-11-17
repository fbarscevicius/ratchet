"""Command line entry point: python -m bookings.cli <command>.

Commands that change data take --store, the path of a JSON store file.
"""

import argparse
import sys
from datetime import date

from .clock import Clock
from .config import DEFAULT_VENUE
from .errors import BookingError, ValidationError
from .models import Customer
from .money import format_money
from .reporting import agenda, render_summary, revenue_summary
from .service import BookingService
from .storage import InMemoryStore, JsonStore
from .timeutil import parse_iso
from .invoicing import render_text


def build_parser():
    parser = argparse.ArgumentParser(prog="bookings")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("rooms", help="list rooms")

    quote = sub.add_parser("quote", help="price a booking")
    quote.add_argument("--room", required=True)
    quote.add_argument("--start", required=True)
    quote.add_argument("--end", required=True)
    quote.add_argument("--tier", default="standard")
    quote.add_argument("--promo")
    quote.add_argument("--extra", action="append", default=[], metavar="NAME=QTY")

    ag = sub.add_parser("agenda", help="list a day's bookings from a JSON store")
    ag.add_argument("--store", required=True)
    ag.add_argument("--date", required=True)

    cust = sub.add_parser("customer", help="add a customer to a JSON store")
    cust.add_argument("--store", required=True)
    cust.add_argument("--id", required=True)
    cust.add_argument("--name", required=True)
    cust.add_argument("--tier", default="standard")

    book = sub.add_parser("book", help="make a booking in a JSON store")
    book.add_argument("--store", required=True)
    book.add_argument("--room", required=True)
    book.add_argument("--customer", required=True)
    book.add_argument("--start", required=True)
    book.add_argument("--end", required=True)
    book.add_argument("--attendees", type=int, default=1)
    book.add_argument("--promo")

    cancel = sub.add_parser("cancel", help="cancel a booking in a JSON store")
    cancel.add_argument("--store", required=True)
    cancel.add_argument("booking_id")

    inv = sub.add_parser("invoice", help="print the invoice of a booking")
    inv.add_argument("--store", required=True)
    inv.add_argument("booking_id")

    sub.add_parser("summary", help="revenue summary").add_argument("--store", required=True)
    return parser


def _service(store):
    return BookingService(DEFAULT_VENUE, store, Clock())


def _cmd_rooms(args, out):
    for room in DEFAULT_VENUE.rooms:
        out.write(f"{room.id}\t{room.name}\t{room.capacity}\t{format_money(room.hourly_rate)}\n")
    return 0


def _parse_extras(items):
    extras = {}
    for item in items:
        name, sep, qty = item.partition("=")
        if not sep or not qty.lstrip("-").isdigit():
            raise ValidationError(f"extra must look like NAME=QTY: {item!r}")
        extras[name] = int(qty)
    return extras


def _cmd_quote(args, out):
    service = _service(InMemoryStore())
    offset = DEFAULT_VENUE.utc_offset_minutes
    quote = service.quote(
        args.room,
        parse_iso(args.start, offset),
        parse_iso(args.end, offset),
        tier=args.tier,
        extras=_parse_extras(args.extra),
        promo_code=args.promo,
    )
    out.write(f"Room hire: {format_money(quote.room_minor)}\n")
    if quote.discount_minor:
        out.write(f"Discount: {format_money(-quote.discount_minor)}\n")
    if quote.extras_minor:
        out.write(f"Extras: {format_money(quote.extras_minor)}\n")
    out.write(f"Net: {format_money(quote.net_minor)}\n")
    return 0


def _cmd_agenda(args, out):
    store = JsonStore(args.store)
    try:
        day = date.fromisoformat(args.date)
    except ValueError:
        raise ValidationError(f"not a date: {args.date!r}")
    for row in agenda(store.all_bookings(), day, DEFAULT_VENUE.utc_offset_minutes):
        out.write(row + "\n")
    return 0


def _cmd_customer(args, out):
    JsonStore(args.store).add_customer(Customer(args.id, args.name, args.tier))
    out.write(f"added {args.id}\n")
    return 0


def _cmd_book(args, out):
    offset = DEFAULT_VENUE.utc_offset_minutes
    service = _service(JsonStore(args.store))
    booking = service.book(
        args.room,
        args.customer,
        parse_iso(args.start, offset),
        parse_iso(args.end, offset),
        args.attendees,
        promo_code=args.promo,
    )
    out.write(f"{booking.id} {booking.invoice_number} {format_money(booking.total_minor)}\n")
    return 0


def _cmd_cancel(args, out):
    booking = _service(JsonStore(args.store)).cancel(args.booking_id)
    out.write(f"{booking.id} refund {format_money(booking.refund_minor)}\n")
    return 0


def _cmd_invoice(args, out):
    out.write(render_text(_service(JsonStore(args.store)).invoice_for(args.booking_id)) + "\n")
    return 0


def _cmd_summary(args, out):
    out.write(render_summary(revenue_summary(JsonStore(args.store).invoices())) + "\n")
    return 0


COMMANDS = {
    "rooms": _cmd_rooms,
    "quote": _cmd_quote,
    "agenda": _cmd_agenda,
    "customer": _cmd_customer,
    "book": _cmd_book,
    "cancel": _cmd_cancel,
    "invoice": _cmd_invoice,
    "summary": _cmd_summary,
}


def main(argv=None, out=None, err=None):
    """Run a command and return the process exit code."""
    out = out or sys.stdout
    err = err or sys.stderr
    args = build_parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args, out)
    except BookingError as exc:
        err.write(f"error: {exc}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
