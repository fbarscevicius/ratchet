# Customer accounts

A trade account is a `Customer(id, name, discount_bp=0, min_life_days=None,
ship_complete=False, export=False, restock_fee_bp=None)`.

## Account discount

`discount_bp` is the customer's account discount in basis points, agreed by the
sales team. How it is applied is in `pricing.md`.

## Shelf life

`min_life_days` is the shortest remaining shelf life, in days, that the
customer accepts on dated goods. `None` means the default in `stock.md`. Any
number that is set, including 0, is the customer's own minimum.

## Complete orders only

Some caterers plan a menu around a full delivery and would rather wait than get
part of it. For a customer with `ship_complete` set, "Short stock" in
`allocation.md` does not apply. If any line of the order cannot be covered in
full by sellable lots, nothing is allocated for any line, the order stays
`open`, and `allocate` raises `InsufficientStock`. When every line can be
covered, the order is allocated as for any other customer.

## Export customers

A customer with `export` set is outside the tax area. No tax is charged on any
quote or invoice for this customer, neither on goods nor on the small order
charge: `tax_cents` is 0. Prices, discounts and the small order charge are the
same as for any other customer.

## Restocking fee

`restock_fee_bp` is a restocking fee rate that the customer negotiated. It
replaces the default rate in `returns.md`. `None` means the default. Any number
that is set, including 0, is the customer's own rate.
