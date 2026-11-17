# Command line

Run `python -m depot.cli <command>`, or call `depot.cli.main(argv, out, err)`.
The tool works on the trade counter catalogue `depot.config.DEFAULT_PRODUCTS`
and prices for the walk-in customer `depot.config.WALK_IN`, who has no account
discount and is not an export customer.

## products

Lists the catalogue, one product per row. Works today; keep it as it is.

## price SKU

Prints the list price of one product. Works today; keep it as it is.

## quote

`quote --line SKU=QTY [--line SKU=QTY ...]`

`--line` may be repeated and is needed at least once. `QTY` is a whole number of
eaches. The command prices the lines as `Warehouse.quote` does for the walk-in
customer and prints these lines, in this order, with every amount written by
`depot.money.format_cents`:

```
<SKU> x<eaches>: <net_cents>
Goods: <goods_cents>
Small order charge: <charge_cents>
Tax: <tax_cents>
Total: <total_cents>
```

There is one `<SKU>` line per `--line`, in the order given. The `Small order
charge` line is left out when the charge is 0. The command returns 0.

A `--line` value that is not `SKU=QTY` with a whole number `QTY` raises
`ValidationError`. An unknown sku raises `NotFound`.

## Errors and exit codes

- Any `DepotError` makes `main` write `error: <message>` and a newline to `err`
  and return 1.
- A command line that the argument parser rejects, or one with no command or a
  `quote` without `--line`, makes `main` write `usage error: <message>` and a
  newline to `err` and return 64.
