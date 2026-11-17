"""Command line tool for the trade counter. See docs/cli.md."""

import argparse
import sys

from . import config
from .catalog import Catalog
from .clock import Clock
from .errors import DepotError, ValidationError
from .money import format_cents
from .service import Warehouse
from .storage import InMemoryStore
from .units import describe_pack


class _Parser(argparse.ArgumentParser):
    """An argument parser that raises instead of exiting."""

    def error(self, message):
        raise _UsageError(message)


class _UsageError(Exception):
    pass


def default_catalog():
    return Catalog(config.DEFAULT_PRODUCTS)


def build_parser():
    parser = _Parser(prog="depot", add_help=False)
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("products", add_help=False)
    price = commands.add_parser("price", add_help=False)
    price.add_argument("sku")
    quote = commands.add_parser("quote", add_help=False)
    quote.add_argument("--line", action="append", required=True)
    return parser


def cmd_products(args, catalog, out):
    for product in catalog.products():
        out.write(
            f"{product.sku:<8} {product.name:<32} {format_cents(product.unit_price_cents):>8} "
            f"{describe_pack(product)}\n"
        )
    return 0


def cmd_price(args, catalog, out):
    product = catalog.get(args.sku.strip().upper())
    out.write(f"{product.sku}: {format_cents(product.unit_price_cents)} per each\n")
    return 0


def parse_line(text):
    """Read 'SKU=QTY' into (sku, eaches)."""
    sku, sep, qty = text.partition("=")
    if not sep or not sku.strip() or not qty.strip().isdigit():
        raise ValidationError(f"a line is SKU=QTY with a whole number QTY, got {text!r}")
    return sku.strip(), int(qty.strip())


def cmd_quote(args, catalog, out):
    lines = [parse_line(text) for text in args.line]
    store = InMemoryStore()
    store.add_customer(config.WALK_IN)
    priced = Warehouse(catalog, store, Clock()).quote(config.WALK_IN.id, lines)
    for line in priced.lines:
        out.write(f"{line.sku} x{line.eaches}: {format_cents(line.net_cents)}\n")
    out.write(f"Goods: {format_cents(priced.goods_cents)}\n")
    if priced.charge_cents:
        out.write(f"Small order charge: {format_cents(priced.charge_cents)}\n")
    out.write(f"Tax: {format_cents(priced.tax_cents)}\n")
    out.write(f"Total: {format_cents(priced.total_cents)}\n")
    return 0


COMMANDS = {
    "products": cmd_products,
    "price": cmd_price,
    "quote": cmd_quote,
}


def main(argv=None, out=None, err=None):
    out = out if out is not None else sys.stdout
    err = err if err is not None else sys.stderr
    try:
        args = build_parser().parse_args(argv)
    except _UsageError as exc:
        err.write(f"usage error: {exc}\n")
        return 64
    if args.command is None:
        err.write("usage error: a command is required\n")
        return 64
    try:
        return COMMANDS[args.command](args, default_catalog(), out)
    except DepotError as exc:
        err.write(f"error: {exc}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
