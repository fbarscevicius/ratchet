# Pricing

Quotes (`Warehouse.quote`) and invoices (`Warehouse.ship`) are priced the same
way. A quote prices the eaches of each line. An invoice prices the shipped
eaches of each line and leaves out lines that shipped nothing. Priced lines keep
the order of the order lines.

## Line price

Each line is priced in three steps. Each step uses the whole cents produced by
the step before.

1. **Gross.** `gross_cents` is the product's `unit_price_cents` times the line's
   eaches.
2. **Quantity break.** The break rate for the line's eaches is read from the
   table below. The break amount is that rate of the gross, rounded. The amount
   after the break is the gross less the break amount.
3. **Account discount.** The account discount amount is the customer's
   `discount_bp` of the amount after the break, rounded. `net_cents` is the
   amount after the break less the account discount amount.

`discount_cents` is the break amount plus the account discount amount. The two
discounts are applied one after the other as above; they are never added into
one rate.

The break is judged on the eaches of the line, whatever unit the line was
ordered in.

| Eaches on the line | Break |
| --- | --- |
| 0 to 119 | none |
| 120 to 479 | 3% |
| 480 or more | 6% |

## Totals

- `goods_cents` is the sum of the line nets.
- `charge_cents` is the small order charge, below.
- `tax_cents` is worked out as `tax.md` says.
- `total_cents` is `goods_cents + charge_cents + tax_cents`.

## Small order charge

Small drops cost as much to pick and deliver as large ones. A quote or invoice
whose goods total is below 200.00 carries a small order charge of 15.00. At or
above that total there is no charge. The charge is never discounted. It is
taxed at the standard rate whatever the tax classes of the goods, see
`tax.md`.
