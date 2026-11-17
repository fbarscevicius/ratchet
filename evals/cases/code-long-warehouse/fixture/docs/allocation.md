# Allocation, shipping and picking

## Placing an order

`Warehouse.place_order(customer_id, lines, ship_on)` records an order with
status `open`. The customer must exist. `ship_on` is the date the order is due
to leave and may not be before today. An order has at least one line and names
each sku once. The lines follow `units.md`.

## Allocating an order

`Warehouse.allocate(order_id)` reserves stock for an order with status `open`.
Any other status raises `ValidationError`. The lines are handled in the order in
which they appear on the order. For each line, the sellable lots of the line's
product are used in allocation order, taking from each lot as many eaches as it
has free, until the line's eaches are covered. Each lot used for a line gives one
`Allocation` holding the eaches taken from it. `line.allocated` is the sum of the
line's allocations.

A lot is sellable for an order when all of these hold:

- its location is not in the `QA` zone;
- it has free eaches: its quantity less the eaches already allocated from it to
  orders that have not shipped;
- if it has an expiry date, that date is at least the customer's minimum
  remaining shelf life after the order's ship date, that is
  `(expires_on - ship_on).days` is at least the minimum. A lot exactly at the
  minimum is sellable. The minimum is the customer's `min_life_days`, or the
  default in `stock.md` when the customer has none.

## Allocation order

Sellable lots are used in this order:

1. Lots with an expiry date come before lots without one. Among lots with an
   expiry date, the earliest expiry date comes first.
2. Among lots with the same expiry date, and among lots without an expiry date,
   the lot with the earliest received date comes first.
3. Lots that are still level are taken in ascending order of lot code.

## Short stock

When the sellable lots cannot cover a line in full, the line takes what they
have and the rest of its eaches are backordered: `line.backordered` is the
line's eaches less `line.allocated`. A line with no sellable stock at all gets
nothing allocated and backorders all its eaches. The later lines of the order
are still allocated. `allocate` raises no error for short stock. The order's
status becomes `partial` when any line has backordered eaches, and `allocated`
otherwise.

Some customers take an order only when it is complete, see `customers.md`.

## Shipping

`Warehouse.ship(order_id)` ships an order with status `allocated` or `partial`.
Any other status raises `ValidationError`. Every open allocation of the order is
shipped: its eaches leave its lot, the allocation is marked shipped and the
line's `shipped` grows by its eaches. Backordered eaches do not ship and stay
recorded on their line. The shipment is invoiced, priced as `pricing.md` says,
with invoice numbers `INV-000001`, `INV-000002` and so on. The order's status
becomes `shipped`, `shipped_on` is today and `invoice_number` is set. An order
with nothing allocated has nothing to ship and raises `ValidationError`.

## Pick list

`Warehouse.pick_list(order_id)` lists what the picker collects for an order: one
`PickLine` per open allocation, giving the lot's location, the sku, the lot code
and the eaches. The lines are sorted in walking order:

1. Pick face (`PF`) lines come before reserve (`RS`) lines.
2. Within a zone, aisles are visited in ascending order.
3. Within an aisle, bays are visited in ascending order in odd-numbered aisles
   and in descending order in even-numbered aisles. Pickers walk up one aisle
   and down the next.
4. Lines at the same location are sorted by sku, then by lot code.
