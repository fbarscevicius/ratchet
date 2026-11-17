# Returns and credit notes

`Warehouse.return_goods(order_id, lot_code, quantity, faulty=False)` takes back
eaches of one lot that shipped on one order, and returns a `CreditNote`.

## When a return is accepted

- The order must have shipped. Otherwise `ValidationError`.
- A return is accepted on any day up to and including the 30th day after the
  order's `shipped_on` date. From the 31st day on it raises `ReturnRefused`.
- `quantity` is a positive whole number of eaches. The lot must have shipped on
  that order. The quantity may be at most the eaches of that lot shipped on that
  order less the eaches of that lot already returned against that order.
  Breaking any of these raises `ValidationError`.
- Perishable goods are taken back only when they are faulty. A return of a
  perishable product that is not marked faulty raises `ReturnRefused`.

## Credit

- `value_cents` is what the customer paid for the returned eaches: the
  `net_cents` of that sku's line on the order's invoice, times `quantity`,
  divided by that line's eaches, rounded.
- `fee_cents` is the restocking fee. A return that is not faulty carries a fee
  of 15% of `value_cents`, rounded. A customer with its own `restock_fee_bp`
  pays that rate instead (`customers.md`). A faulty return carries no fee.
- `credit_cents` is `value_cents` less `fee_cents`.
- Credit notes are numbered `CN-000001`, `CN-000002` and so on, in their own
  sequence. `issued_on` is today. A credit note carries no tax; finance adjusts
  tax separately.

## Where returned goods go

- Goods that are not faulty go back into the lot they came from. That lot's
  quantity grows by the returned eaches, and they can be sold again.
- Faulty goods go to quarantine. They are put in the lot whose code is the
  original lot code followed by `-QA` (for example `B7781-QA`), at location
  `QA-01-01`, with the same sku, received date and expiry date as the original
  lot. The first faulty return from a lot creates that quarantine lot; later
  ones add to its quantity. The original lot does not change. Quarantined goods
  count as on hand and are not available.
