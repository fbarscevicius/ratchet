# Public API

Everything listed here is public. Names, argument order, argument names, field
names and return types stay as they are. New work may add names and fields; it
may not rename or remove the ones below.

## depot.errors

`DepotError(Exception)` is the base of every package error. Its subclasses are
`ValidationError`, `NotFound`, `InsufficientStock`, `ReturnRefused` and
`StorageError`. `ShortDated` is a subclass of `ValidationError`.

## depot.models

- `Product(sku, name, unit_price_cents, tax_class="standard", perishable=False,
  inner_qty=1, inners_per_case=1, case_only=False, reorder_point=0,
  reorder_qty=0)`, frozen. Fields are explained in `catalog.md`.
- `Customer(id, name, discount_bp=0, min_life_days=None, ship_complete=False,
  export=False, restock_fee_bp=None)`, frozen. Fields are explained in
  `customers.md`.
- `Lot(lot_code, sku, location, quantity, received_on, expires_on=None)`.
- `OrderLine(sku, quantity, uom="EA", eaches=0, allocated=0, shipped=0,
  backordered=0)`. `quantity` counts the line's unit `uom`. `eaches`,
  `allocated`, `shipped` and `backordered` count eaches. `backordered` is new,
  see `allocation.md`, "Short stock".
- `Order(id, customer_id, ship_on, lines, status="open", created_on=None,
  shipped_on=None, invoice_number=None)`. `lines` is a list of `OrderLine`.
  `status` is one of `open`, `allocated`, `partial` (new) and `shipped`.
- `Allocation(order_id, line_no, sku, lot_code, quantity, shipped=False)`.
  `line_no` is the position of the line on the order, counting from 0.
- `PickLine(location, sku, lot_code, quantity)`, frozen.
- `PricedLine(sku, eaches, gross_cents, discount_cents, net_cents, tax_class)`,
  frozen.
- `Priced(lines, goods_cents, charge_cents, tax_cents, total_cents)`, frozen.
  `lines` is a tuple of `PricedLine` in the order of the order lines.
- `Invoice(number, order_id, issued_on, lines, goods_cents, charge_cents,
  tax_cents, total_cents)`, frozen.
- `CreditNote(number, order_id, lot_code, sku, quantity, value_cents,
  fee_cents, credit_cents, faulty, issued_on)`, frozen.
- `Suggestion(sku, available, quantity)`, frozen.

## depot.catalog

`Catalog(products=())` with `add(product)`, `get(sku)` (raises `NotFound`) and
`products()` (sorted by sku).

## depot.clock

`Clock().today()`, and `FixedClock(day)` with `today()`, `set(day)` and
`advance(days=1)`.

## depot.storage

`InMemoryStore()` and `JsonStore(path)` have the same methods: `add_customer`,
`get_customer`, `customers`, `add_lot`, `get_lot`, `has_lot`, `update_lot`,
`lots(sku=None)`, `add_order`, `get_order`, `update_order`, `orders`,
`add_allocation`, `allocations(order_id=None, lot_code=None, open_only=False)`,
`set_allocations(order_id, allocations)`, `add_invoice`, `get_invoice(number)`,
`invoice_for_order(order_id)`, `add_credit_note`, `credit_notes(order_id=None)`
and `next_sequence(name)`. `next_sequence` returns 1, 2, 3 and so on for each
call with the same name. Getters raise `NotFound` for an unknown key.

A `JsonStore` writes its file after every change. A `JsonStore` opened again on
the same path holds everything the store held: customers, lots, orders with
every field of every order line, allocations, invoices, credit notes and the
sequence counters. A file that is not a valid store raises `StorageError`.

## depot.service

`Warehouse(catalog, store, clock)` with:

- `receive(lot_code, sku, quantity, location, expires_on=None, received_on=None) -> Lot`
- `on_hand(sku) -> int`, `allocated(sku) -> int`, `available(sku) -> int`, in
  eaches (`stock.md`)
- `adjust(lot_code, counted) -> int` (the change in eaches)
- `replenishment() -> list[Suggestion]`
- `place_order(customer_id, lines, ship_on) -> Order`. Each item of `lines` is
  `(sku, quantity)` or `(sku, quantity, uom)`.
- `get_order(order_id) -> Order`
- `allocate(order_id) -> Order`
- `release(order_id) -> Order`
- `pick_list(order_id) -> list[PickLine]`
- `quote(customer_id, lines) -> Priced`. `lines` is given as for `place_order`.
  A quote checks and reserves no stock.
- `ship(order_id) -> Invoice`
- `invoice_for(order_id) -> Invoice`
- `return_goods(order_id, lot_code, quantity, faulty=False) -> CreditNote`
- `credit_notes(order_id=None) -> list[CreditNote]`

## depot.money

`round_half_even(numerator, denominator)`, `percent_bp(amount, basis_points)`,
`format_cents(cents)`, `parse_cents(text)`, `split_evenly(total, parts)`.

## depot.cli

`main(argv=None, out=None, err=None) -> int`. `out` and `err` are text streams.
