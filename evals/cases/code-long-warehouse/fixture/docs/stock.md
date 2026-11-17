# Stock rules

## Lots

Stock is held in lots. A lot is one receipt of one product at one location. It
records the lot code, the sku, the location code, the quantity in eaches, the
date it was received (`received_on`) and, for perishable products, the expiry
date (`expires_on`). Every lot of a perishable product has an expiry date. Lots
of other products have none.

## Locations

A location code has three parts, `ZONE-AA-BB`: the zone, the aisle (two
digits) and the bay (two digits), for example `PF-03-12` is pick face, aisle 3,
bay 12. Aisles and bays run from 01 to 99. The zones are:

| Zone | Meaning |
| --- | --- |
| `PF` | Pick face: shelving that pickers reach from the floor. |
| `RS` | Reserve: high racking, reached with a reach truck. |
| `QA` | Quarantine: goods on hold for inspection. Never sold. |

## Receiving

`Warehouse.receive(lot_code, sku, quantity, location, expires_on=None,
received_on=None)` books a new lot and returns it.

- The lot code must be non-empty text. It is stored in upper case.
- The quantity is a positive whole number of eaches.
- The location must be a valid code. Goods may be received into any zone,
  including `QA` for goods held for inspection on arrival.
- `received_on` is today unless it is given.
- A perishable product needs an expiry date at least 14 days after the received
  date. A shorter one raises `ShortDated`; no expiry date at all raises
  `ValidationError`. A product that is not perishable must not be given an
  expiry date (`ValidationError`).

## Stock levels

For one product:

- **On hand** is every each in every lot of the product, in every zone.
- **Allocated** is the eaches in allocations to orders that have not shipped.
- **Available** is on hand, less the eaches in lots in the `QA` zone, less the
  allocated eaches. It is what can still be promised to a new order.

`Warehouse.on_hand`, `Warehouse.allocated` and `Warehouse.available` return
these numbers. When an order ships, its eaches leave their lots, so they are no
longer on hand and no longer allocated.

## Stock counts

`Warehouse.adjust(lot_code, counted)` sets a lot's quantity to the number found
in a count and returns the change. The count is a whole number of at least 0. A
count below the eaches allocated from that lot raises `ValidationError` and
changes nothing. A lot counted at 0 stays on record.

## Shelf life

Customers do not want goods that are about to expire. The default minimum
remaining shelf life is 7 days. A customer may have its own minimum, see
`customers.md`. `allocation.md` says how the minimum is applied.

## Replenishment

`Warehouse.replenishment()` lists the products that the buyers should reorder,
as one `Suggestion` per product, sorted by sku.

- A product needs reordering when its available stock is at or below its
  reorder point.
- A product with `reorder_qty` 0 is not replenished and is never listed.
- `Suggestion.available` is the product's available stock and
  `Suggestion.quantity` is its `reorder_qty`.
