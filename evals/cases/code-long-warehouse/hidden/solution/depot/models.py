"""Records used across the package."""

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

TAX_CLASSES = ("standard", "reduced", "zero")


@dataclass(frozen=True)
class Product:
    """A catalogue item. Prices are per each, in cents. See docs/catalog.md."""

    sku: str
    name: str
    unit_price_cents: int
    tax_class: str = "standard"
    perishable: bool = False
    inner_qty: int = 1
    inners_per_case: int = 1
    case_only: bool = False
    reorder_point: int = 0
    reorder_qty: int = 0


@dataclass(frozen=True)
class Customer:
    """A trade account. See docs/customers.md."""

    id: str
    name: str
    discount_bp: int = 0
    min_life_days: Optional[int] = None
    ship_complete: bool = False
    export: bool = False
    restock_fee_bp: Optional[int] = None


@dataclass
class Lot:
    """One receipt of one product, held at one location."""

    lot_code: str
    sku: str
    location: str
    quantity: int
    received_on: date
    expires_on: Optional[date] = None


@dataclass
class OrderLine:
    """One product on an order. `eaches` is the quantity converted to eaches."""

    sku: str
    quantity: int
    uom: str = "EA"
    eaches: int = 0
    allocated: int = 0
    shipped: int = 0
    backordered: int = 0


@dataclass
class Order:
    """A customer order. Status: open, allocated, partial, shipped."""

    id: str
    customer_id: str
    ship_on: date
    lines: list = field(default_factory=list)
    status: str = "open"
    created_on: Optional[date] = None
    shipped_on: Optional[date] = None
    invoice_number: Optional[str] = None

    def line_for(self, sku):
        for line in self.lines:
            if line.sku == sku:
                return line
        return None


@dataclass
class Allocation:
    """Eaches of one lot reserved for one order line."""

    order_id: str
    line_no: int
    sku: str
    lot_code: str
    quantity: int
    shipped: bool = False


@dataclass(frozen=True)
class PickLine:
    location: str
    sku: str
    lot_code: str
    quantity: int


@dataclass(frozen=True)
class PricedLine:
    sku: str
    eaches: int
    gross_cents: int
    discount_cents: int
    net_cents: int
    tax_class: str


@dataclass(frozen=True)
class Priced:
    """A priced set of lines: a quote, or the body of an invoice."""

    lines: tuple
    goods_cents: int
    charge_cents: int
    tax_cents: int
    total_cents: int


@dataclass(frozen=True)
class Invoice:
    number: str
    order_id: str
    issued_on: date
    lines: tuple
    goods_cents: int
    charge_cents: int
    tax_cents: int
    total_cents: int


@dataclass(frozen=True)
class CreditNote:
    number: str
    order_id: str
    lot_code: str
    sku: str
    quantity: int
    value_cents: int
    fee_cents: int
    credit_cents: int
    faulty: bool
    issued_on: date


@dataclass(frozen=True)
class Suggestion:
    """A replenishment suggestion."""

    sku: str
    available: int
    quantity: int


def order_id(sequence):
    return f"SO-{sequence:05d}"
