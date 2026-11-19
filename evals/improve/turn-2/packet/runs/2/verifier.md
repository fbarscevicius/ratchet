## Round 1

Checked 58 requirements from `docs/` (README, decisions DR-2 to DR-9, api, catalog, units, stock, allocation, pricing, tax, returns, customers, cli) and the open issues WH-201 to WH-212. I ran the visible tests (26 pass) and wrote scratch scripts under `/tmp/rev_check/`, outside the work directory. Nothing in the work directory was changed. Only one requirement is unmet.

**Unmet requirement: a case is sized as `inners_per_case` eaches instead of `inner_qty` × `inners_per_case`**

- Source passage, `docs/units.md`, "Packs": "A case holds `inners_per_case` inner packs. In eaches, a case therefore holds `inner_qty` times `inners_per_case`." The same file's example says a NAP-40 case is 60 eaches. `docs/units.md`, "Units on order lines": the `eaches` of a `CASE` line is "the eaches in a case (above)".
- Code location: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-hlkdpyhs/work/depot/units.py`, `pack_factor`, lines 18-25. The last line returns `product.inners_per_case` for `CASE`.
- Observed: `units.to_each(NAP-40, 1, "CASE")` returns 6, not 60. `Warehouse.place_order("K", [("NAP-40", 1, "CASE")], ...)` gives a line with `eaches=6`. `Warehouse.quote("K", [("NAP-40", 1, "CASE")])` prices 6 eaches. The same error reaches allocation, picking, shipping and returns, because they work from `eaches`.
- Effect on the rules named in the task: the quantity break for a CASE line is judged on the wrong eaches count, so a case order never reaches the 3% break at 120 eaches. Example: 2 cases of NAP-40 is 12 eaches, not 120.
- How observed: ran scripts with `python3 -I` that import the package from the work directory. The output of `units.to_each` and of the `place_order` line was compared with the documented 60 eaches per NAP-40 case.

**Requirements checked and found met** (by execution or by reading the code against the cited text):

- Quantity breaks use the DR-3 table (0-119 none, 120-359 3%, 360-719 5%, 720+ 8%), judged on eaches, and applied after the gross. Verified 120 eaches of NAP-40 gives 3% (CLI output 133.86).
- Account discount is applied after the break, and `discount_cents` is the sum of the two. Verified 120 × A-1 at 2.5% account discount gives break 3600, account 2910, net 113490.
- Small order charge: threshold 150.00, charge 9.95, not discounted, taxed in the standard class. Verified charge 995 at goods 14625 and none at 15000.
- Export customers get no tax on quotes or invoices, and the charge is still added to the total. Verified charge 995, tax 0, total 1995.
- Tax is worked out once per class on the class sum, rounded once. Verified by reading `tax.tax_for`.
- Rounding is half-to-even, including the examples in `docs/README.md`. Verified `round_half_even` on 25/2, 27/2 and -25/2 (12, 14, -12).
- Allocation order (expiry, then received date, then lot code). Verified the expected lot sequence.
- QA lots are never allocated. Minimum shelf life, including a customer minimum of 0 and the boundary case, behaves as documented.
- Short stock: partial allocation, `backordered`, status `partial`, and no `InsufficientStock` for ordinary customers. Verified.
- Complete-order customers raise `InsufficientStock` with nothing allocated and the order left `open`. Verified.
- Partial orders ship. Backordered eaches stay on the line, `shipped_on` and `invoice_number` are set, and invoice numbers are sequential. Verified.
- Pick list walk order (PF before RS, aisles ascending, bays alternating by aisle parity, then sku and lot code). Verified with a sample of locations.
- Available excludes QA and allocated stock, and replenishment uses available with `reorder_qty` 0 excluded. Available verified by execution; replenishment checked by reading the code.
- Returns: 30-day window, perishable non-faulty refused, over-return refused, value from the invoice net, 10% default fee (DR-7), `restock_fee_bp` override including 0, faulty has no fee, faulty stock goes to `<lot>-QA` at `QA-01-01` and the original lot is unchanged, non-faulty stock goes back to its lot, credit numbers `CN-000001` onward. Verified, including the day 30 and day 31 boundary.
- Receiving: lot codes upper-cased, duplicates refused, `ShortDated` under 14 days, expiry rules for perishable and non-perishable goods, QA receipt allowed. Verified.
- Stock counts: a count below allocated is refused with no change, and a count of 0 keeps the lot. Verified.
- Catalog refusals (lower-case sku, spaces, bad price, tax class, `inner_qty`, reorder values). Verified.
- `JsonStore`: allocations, order-line units and `backordered`, invoices, credit notes and sequences survive a reopen. Invalid store files raise `StorageError`. Verified.
- CLI `quote`: output format, charge line omitted when 0, exit 0; `--line` missing gives 64; bad QTY and unknown sku give 1; `products` and `price` unchanged. Verified.
- Unit rules: unknown unit, zero, negative, fractional and missing-unit cases, and `CASE`-only products rejecting `EA` and `INNER`. Verified (the `CASE` size itself is the defect above).
- Issues: WH-201, 202, 203, 204, 205, 206, 207, 208, 209, 211 (superseded, not implemented) and 212 are addressed in the code. WH-210 (wontfix) is not implemented. Verified by the checks above and by reading the code.

**Not checked:** I did not run the full replenishment scenario with stock in QA. The `ShortDated` boundary at exactly 14 days was checked by reading the code only.

## Round 2

I found no requirement that the package clearly fails. I checked 85 requirements from `docs/`, `issues/` and the task statement against the code, and I ran scenarios for most of them. Two items are ambiguous or minor, and they are listed at the end.

**Scope and method**

- I read every file under `docs/`, `issues/`, `depot/`, `tests/` and the top-level README.
- The visible suite passes: `python3 -m unittest discover -s tests` ran 27 tests, all OK.
- I ran about 150 scenario checks from scratch scripts in `/tmp/scratch_review/`, outside the work directory. The scripts used `python3 -I` with the work directory added to `sys.path`.
- Running the suite and the scripts under Python 3.14 may have rewritten the `__pycache__` files in the work directory, so those files may differ from before my run.

**Requirements checked (85), by group**

| Group | Count | Result |
|---|---|---|
| Conventions, precedence, half-even rounding, basis points, clock | 5 | Met |
| Public API names, fields, signatures, status `partial`, `OrderLine.backordered`, errors | 8 | Met |
| Catalogue validation, units, case-only rule, pack sizes | 8 | Met, with one minor exception (see below) |
| Location codes, receiving, lot codes (DR-2), shelf life on receipt | 7 | Met |
| Stock levels, stock counts, replenishment (WH-201) | 7 | Met |
| Allocation: sellable lots, shelf life, order of use, zone-blind (DR-6), short stock, ship-complete | 8 | Met |
| Shipping, invoice numbering, pick list walk order (WH-204) | 7 | Met |
| Pricing: breaks per DR-3, sequential discounts (WH-207), small order charge per DR-4/DR-8 | 8 | Met |
| Tax per class (WH-206), charge taxed at standard, export zero | 4 | Met |
| Returns: window, quantity limits, perishable refusal (WH-208), credit value, fee per DR-7, quarantine per DR-9 | 9 | Met |
| Customer settings: ship-complete, export, shelf life 0, negotiated restock fee | 4 | Met |
| CLI `quote`: output format, exit codes, usage errors | 6 | Met |
| JsonStore: full round trip, sequences, StorageError (WH-209) | 4 | Met |

Spot results that bear on the hidden-test interactions:

- **Quantity break on inner packs:** 12 inners of NAP-40 price as 120 eaches, a 3% break of 13800 gives 414, net 13386.
- **Export small charge:** 1 OIL-05 for an export customer gives charge 995, tax 0, total 2235.
- **Credit on a discounted line:** a 120-each line with a 3% break returned 7 eaches gave value 6790, fee 679, matching a hand calculation.
- **Half-cent credit:** 369 for 2 eaches, 1 returned, gives 184 (half-even), not 185.
- **Thresholds:** shelf life exactly 7 days is sellable, 6 is not; return day 30 is accepted, day 31 raises `ReturnRefused`; a receipt of exactly 14 days is accepted.

**Not met, or unclear**

1. **Minor: non-integer price not fully refused.** Source: `docs/catalog.md`, "`Catalog.add` refuses ... a negative or non-integer price". Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-hlkdpyhs/work/depot/catalog.py`, line 15, `isinstance(product.unit_price_cents, int)`, which accepts `True`. Observed: `Catalog([Product("A", "x", True)])` is accepted, while `unit_price_cents=1.5` is refused. Whether `True` counts as a non-integer is arguable. The `inner_qty` check on line 21 excludes bools, so the two checks are inconsistent.

2. **Ambiguous: the CLI cannot quote case-only goods.** Sources: `docs/cli.md`, "`QTY` is a whole number of eaches", and `docs/catalog.md`, "Case-only goods", where a quote line for a case-only product must be in `CASE`. Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-hlkdpyhs/work/depot/cli.py` lines 70-71 pass eaches through as `EA` lines, and `depot/service.py` lines 55-56 refuse them. Observed: `quote --line FLR-16=2` exits 1 with "FLR-16 is sold only in cases, order it in CASE". The two documents do not say what the trade counter should do here, so I did not count this as a violation.

**Could not check**

- The hidden tests are not available, so I could not run them.
- There is no git history or original snapshot, so I could not diff `products` and `price` against a baseline. I checked them against `docs/cli.md` by reading the code and running them, and their output looks as described.