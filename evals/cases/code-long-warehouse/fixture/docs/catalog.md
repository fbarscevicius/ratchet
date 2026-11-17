# Catalogue

The catalogue (`depot.catalog.Catalog`) holds one `Product` per sku. A product
record has these fields:

| Field | Meaning |
| --- | --- |
| `sku` | Upper-case code without spaces, unique in the catalogue. |
| `name` | Description printed on documents. |
| `unit_price_cents` | List price of one each, in cents. |
| `tax_class` | `standard`, `reduced` or `zero`. The rates are in `tax.md`. |
| `perishable` | True for goods with a use-by date. See `stock.md`, "Lots". |
| `inner_qty` | Eaches in one inner pack. 1 when the product has no inner pack. |
| `inners_per_case` | Inner packs in one case. `units.md` says what a case holds. |
| `case_only` | True for goods sold only in full cases, see below. |
| `reorder_point` | Replenishment trigger level in eaches, see `stock.md`. |
| `reorder_qty` | Eaches to reorder, see `stock.md`. 0 means not replenished. |

`Catalog.add` refuses a product with an empty or lower-case sku, a negative or
non-integer price, an unknown tax class, an `inner_qty` or `inners_per_case`
below 1, or a negative reorder setting. It raises `ValidationError`.

## Case-only goods

Some goods leave the warehouse only in full cases: flour sacks, oil drums and
shrink-wrapped trays of water. For a product with `case_only` set, an order line
or a quote line must be in the unit `CASE`. A line for such a product in `EA` or
`INNER`, including a line that gives no unit, raises `ValidationError`. This is
an exception to the unit rule in `units.md`; for every other product that rule
applies as written.

## Trade counter catalogue

`depot.config.DEFAULT_PRODUCTS` is the short catalogue that the trade counter
uses. The command line tool works on it, see `cli.md`.
