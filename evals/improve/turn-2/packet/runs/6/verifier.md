## Round 1

I checked 72 requirements (the rule files, decision log, open issues, API and constraints), and two are not met.

**Not met**

1. **CASE eaches are wrong.** Source: `docs/units.md`, "Packs": "In eaches, a case therefore holds `inner_qty` times `inners_per_case`", with the example that NAP-40 has a case of 60 eaches. Also `docs/units.md`, "Units on order lines", and `issues/WH-202.md`, which asks for the units in `units.md` to be accepted. Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-svmv9tbj/work/depot/units.py:25` returns `product.inners_per_case` for `CASE`, leaving out `inner_qty`. Observed: `to_each(NAP-40, 1, "CASE")` returns 6 instead of 60. `Warehouse.place_order` and `Warehouse.quote` with `("NAP-40", 1, "case")` also give 6 eaches. The INNER and TOM-25 cases are correct, since TOM-25 has `inner_qty` 1.

2. **Lots with the same expiry are not ordered by received date.** Source: `docs/allocation.md`, "Allocation order", rule 2: "Among lots with the same expiry date, and among lots without an expiry date, the lot with the earliest received date comes first." Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-svmv9tbj/work/depot/allocation.py:13` uses `(lot.expires_on or date.max, lot.lot_code)` and never looks at `received_on`. Observed:
   - Two undated lots of one sku: `ZZ1` received 2026-10-01 and `AA1` received 2026-11-01. A 5-each order allocated `AA1`, not `ZZ1`.
   - Two dated lots with the same expiry: `ZZ2` received 2026-10-01 and `AA2` received 2026-11-01. The order allocated `AA2`.

**Checked and met (by running or by reading)**

- Quantity break table from DR-3 (120/360/720 at 3%, 5%, 8%): read in `pricing.py:10-14`. Break and account discount applied in sequence (WH-207): a 120-each line at 1000 with 2.5% gives net 113490.
- Small order charge at 150.00 and 9.95 (DR-4, DR-8): `config.py:10-11`. Charge 995 observed. The charge is taxed at standard (tax 199 on a 995 charge with no standard goods) and is zero for export customers.
- Tax per class, rounded once (`tax.md`): a three-line 999 standard quote with charge gives tax 399.
- Available stock excludes QA and allocated eaches, and replenishment uses it (WH-201): observed 200 available of 250 on hand, and a product held only in QA is listed for reorder with available 0.
- Short stock backorders, `partial` status, and shipping a partial order (WH-203): observed `partial`, 200 allocated, 30 backordered, then shipped as `INV-000001`.
- Ship-complete customers raise `InsufficientStock` and nothing is allocated.
- Returns (WH-208 and `returns.md`):
  - faulty goods go to `LOT-A-QA` at `QA-01-01` and the original lot is not restored;
  - a non-faulty perishable return raises `ReturnRefused`;
  - the credit is based on the discounted invoice net (9458 for 10 eaches);
  - the default fee is 10% (DR-7), and a negotiated 5% fee is respected;
  - a return on day 30 is accepted and on day 31 is refused.
- Lot-code uniqueness (DR-2), the ShortDated boundary at 14 days, the default shelf life of 7 days with an exact-7-day lot sellable, and a customer minimum of 0.
- Count adjustment refused below the allocated eaches, and a lot counted at 0 stays on record.
- Pick list walking order (WH-204): even aisles run in descending bay order and PF comes before RS.
- JsonStore reopen keeps allocations, pick lists, the order-line unit and `backordered` (WH-209).
- CLI `quote` output format, `error:` exit 1 for `--line` values that are not whole numbers and for unknown skus, and `usage error` exit 64 for a missing `--line` and an unknown command.
- Wontfix WH-210 (no pack rounding) and superseded WH-211 (no zone priority) are not implemented, and the stale constants from DR-3, DR-4, DR-8 and DR-9 are gone.
- The 28 visible tests pass.

**Not verified**

- `products` and `price` in the CLI are documented as "keep it as it is", but I had no baseline to compare against.
- Several rules were checked by reading the code only, including the 719/720 break boundary, the invoice-only line filter, and the `CN-` numbering.

The scratch scripts are in `/tmp/rev/` (`check1.py` to `check4.py`). I made no changes to the work directory.

## Round 2

I checked the work against every rule, decision and open issue, and found five requirements that are not met. Four are small public-API and edge-case deviations; the remaining one is an input-validation gap. The rule behaviour itself matched the documents in every case I tested. I checked 65 requirements in total. The visible tests pass (30 tests).

**Not met**

1. **Public method argument names differ from `api.md`.** `docs/api.md` ("Public API" preamble) says argument names stay exactly as listed, and `depot.service` lists `get_order(order_id)`, `allocate(order_id)`, `release(order_id)`, `pick_list(order_id)`, `ship(order_id)`, `invoice_for(order_id)`, `return_goods(order_id, lot_code, quantity, faulty=False)` and `credit_notes(order_id=None)`. The code names the first parameter `order_id_` in every one of these: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-svmv9tbj/work/depot/service.py:80, 83, 88, 91, 99, 127, 131, 140`. Observed with `inspect.signature`, and `wh.get_order(order_id="SO-00001")` raises `TypeError: ... unexpected keyword argument 'order_id'`.

2. **`Order.lines` has a default that `api.md` does not list.** `docs/api.md` gives `Order(id, customer_id, ship_on, lines, status="open", ...)`, with no default on `lines`. `depot/models.py:71` uses `lines: list = field(default_factory=list)`. Observed with `inspect.signature`. This is minor, since existing calls still work.

3. **A non-ASCII digit in `--line` escapes as an uncaught `ValueError`.** `docs/cli.md` ("quote") says a `--line` value without a whole-number `QTY` raises `ValidationError`. `depot/cli.py:62` uses `qty.isdigit()`, which accepts `²`, and `depot/cli.py:64` calls `int(qty)`, which then fails. Observed: `main(["quote", "--line", "TOM-25=²"])` raises `ValueError` out of `main`, which only catches `DepotError`. Arabic-Indic digits such as `٣` are accepted and priced.

4. **`Catalog.add` accepts a boolean unit price.** `docs/catalog.md` says `Catalog.add` refuses "a negative or non-integer price" with `ValidationError`. `depot/catalog.py:15` checks `isinstance(..., int)`, which passes for `True`. Observed: `Product("X1", "x", True)` is accepted. This is minor.

5. **Location codes accept non-ASCII digits.** `docs/stock.md` ("Locations") defines aisle and bay as two digits. `depot/locations.py:10` uses `\d`, which matches Unicode digits. Observed: `receive(..., "PF-\u0661\u0662-\u0661\u0661")` is accepted and stored as `PF-12-11`. This is minor.

**Checked and met**

- Decision precedence and the higher-number rule (`docs/README.md`, `docs/decisions.md`), with DR-3, DR-4/DR-8 (15000 threshold, 995 charge), DR-5, DR-6, DR-7 (`config.py:15`, 10% default), DR-9 (`config.py:16`, `QA-01-01`) and DR-2 (`inventory.py:47-51`).
- WH-210 and WH-211 are not implemented.
- WH-201 (`inventory.py:35-41`, `replenishment.py:14-21`), WH-202, WH-203 (`allocation.py:61-89`), WH-204 (`picking.py:16-24`), WH-205 (`pricing.py:43-62`, `tax.py:16-26`), WH-206, WH-207 (`pricing.py:10-40`), WH-208 (`returns.py:67-102`), WH-209 (`storage.py:155-177`, `serialization.py`) and WH-212 (`cli.py:67-80`).
- Units, case-only products, allocation order, sellable-lot rules, shelf-life boundaries, ship-complete, partial status and shipping.
- Pick-list walking order, returns window (days 30 inclusive, 31 refused), perishable refusal, quarantine lot naming and credit notes.
- Stock levels, adjustments, receiving rules, the JSON store reopen (sequences, allocations, units, backorders) and the CLI quote format and exit codes.
- Money handling: no floats anywhere, and the clock is used for every "today".
- Numeric check: I compared 3,000 random quotes and 1,500 random returns against an independent Fraction-based reference, with zero mismatches.

**Not verified**

- `docs/README.md` says behaviour the documents do not contradict must not change. There is no git history or original copy in the work directory, so I could not diff against it. The `products` and `price` CLI commands ("keep it as it is") were checked only for plausible output.
- I did not run the hidden tests.
- My probe scripts live in `/tmp/probe_scratch`, outside the work directory. Running Python without `-B` may have refreshed existing bytecode under `depot/__pycache__` and `tests/__pycache__`; no new source files were created.