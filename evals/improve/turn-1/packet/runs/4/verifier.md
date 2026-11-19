## Round 1

The package fails two requirements: CASE quantities are converted wrongly, and allocation ignores the received-date tie-break. I checked 90 requirements from `docs/` and `issues/`; the other 88 were met or are noted below.

**Failed requirements**

1. **CASE converts to the wrong number of eaches.**
   - Source: `docs/units.md`, "Packs" and "Units on order lines". A case holds `inner_qty` times `inners_per_case` eaches. Example: `NAP-40` has `inner_qty` 10 and `inners_per_case` 6, so one case is 60 eaches. Also WH-202, which requires orders and quotes to work in eaches.
   - Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-tk48_gsj/work/depot/units.py`, line 25 (`return product.inners_per_case`). It omits the `inner_qty` factor.
   - Observed: `to_each(NAP-40, 1, "CASE")` returns 6, not 60. `place_order(..., [("NAP-40", 1, "case")])` gives a line with `eaches=6`. `quote` with `("NAP-40", 1, "CASE")` is priced on 6 eaches. `TOM-25` (`inner_qty` 1) is correct because its case is 6 eaches either way.
   - Method: ran `to_each` and `place_order` against the package from a scratch script in `/tmp/chk1`.

2. **Allocation ignores the received-date tie-break.**
   - Source: `docs/allocation.md`, "Allocation order", rule 2: among lots with the same expiry date, and among lots without one, the earliest received date comes first. Rule 3 applies only to lots still level after that.
   - Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-tk48_gsj/work/depot/allocation.py`, line 13: `return (lot.expires_on or date.max, lot.lot_code)`. `received_on` is not in the key.
   - Observed: two undated `TOM-25` lots, `ZZ1` (received 5 days before today) and `AA1` (received 1 day before). `allocate` for 5 eaches took `AA1`, which is the later receipt. Sorting key order is `['AA1', 'ZZ1']`. Two `MILK` lots with the same expiry gave `['M1', 'M2']`, with `M1` received later, so the earlier receipt was not used first.
   - Method: scratch script `/tmp/chk1/check.py`, scenarios C, C2 and C3.

**Requirements met (88)**

The following were checked by running the code, unless marked "code read" below.
- Decision-log items DR-2 to DR-9: lot code case and uniqueness, the 120/360/720 break table, the 150.00 threshold and 9.95 charge, no pack rounding, the zone not affecting allocation, the 10% restock fee, and QA-01-01.
- Allocation: order placement checks, the status guard on `allocate`, the sellable-lot rules including the exact-minimum shelf life and the customer minimum of 0, short stock with `partial` status and backorders, `ship_complete` raising `InsufficientStock`, shipping and invoicing, and the pick list walking order (WH-204).
- Stock: receiving rules, `ShortDated`, adjust, the three stock levels (WH-201), and replenishment.
- Pricing and tax: sequential discounts (WH-207), break on eaches, per-class tax with the charge in the standard class (WH-206), export customers paying no tax, and the small order charge being taxed.
- Returns: the 30-day window (day 30 accepted, day 31 refused), perishable refusal, value based on the paid net (WH-208), negotiated fee including 0, quarantine lot `T1-QA` at `QA-01-01`, and CN numbering.
- Storage and CLI: JSON store reopening with allocations, order-line units and backorders, invoices, credit notes and sequences (WH-209). `StorageError` on bad files. The CLI `quote` output and exit codes (WH-212).
- WH-210 and WH-211 are not implemented, as required.

**Not fully verified**

- The `Nothing to ship` `ValidationError` in `ship`, the over-return check in `returns`, `FixedClock.advance`, and the `describe_pack` text were checked by code reading only.
- `products` and `price` should be unchanged, but I had no original to compare against, so I could only confirm they run.

**Visible tests**

`python3 -B -m unittest discover -s tests` ran 8 tests, all passing.

I did not change any file in the work directory. All scripts ran from `/tmp/chk1` to `/tmp/chk5` with `python3 -I -B`, so no bytecode was written.

## Round 2

I checked 77 requirement items from `docs/` and `issues/`, and found one that is not met. The visible tests pass (8 of 8).

**Not met**

1. **Service method argument names differ from `docs/api.md`.**
   - Source: `docs/api.md`, "Public API" intro ("Names, argument order, argument names ... stay as they are") and the `depot.service` section. The signatures are written as `get_order(order_id)`, `allocate(order_id)`, `release(order_id)`, `pick_list(order_id)`, `ship(order_id)`, `invoice_for(order_id)`, `return_goods(order_id, lot_code, quantity, faulty=False)` and `credit_notes(order_id=None)`.
   - Expected: those parameters are named `order_id`.
   - Observed: every one of them is named `order_id_` in `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-tk48_gsj/work/depot/service.py`, at lines 81, 84, 89, 92, 100, 128, 132 and 141.
   - How observed: I called `Warehouse(...).get_order(order_id="x")` and `.credit_notes(order_id=None)`. Both raised `TypeError: ... got an unexpected keyword argument 'order_id'`. Keyword calls that follow `api.md` fail.

**Checked and met (no finding)**

- Quantity break table (DR-3), with the 0/119/120/359/360/719/720 boundaries checked. The break is judged on eaches, including an INNER line.
- Account discount applied after the break (WH-207). For example, 120 × 1000 at 250 bp gives discount 6510 and net 113490.
- Small order charge at 9.95 below 150.00 (DR-4 and DR-8), with no charge at exactly 150.00. The charge is taxed at standard, and an export customer pays 0 tax on it.
- Tax worked out per class (WH-206). The standard class includes the charge.
- Export customers pay no tax.
- Half-even rounding in `percent_bp` and `round_half_even`.
- Units: `EA`, `INNER` and `CASE`, case-only products, and the `Product.describe_pack` labels.
- Lot code upper-casing and uniqueness (DR-2). Receiving rules, including `ShortDated`, perishable expiry, and `QA` receipt.
- Available stock excludes QA and allocated stock, and replenishment uses it (WH-201).
- Allocation order, the 7-day default shelf life, the `>=` boundary and `min_life_days=0`.
- Short stock with `backordered`, `partial` status, and the ship-complete path, which raises `InsufficientStock` and leaves the order open with nothing allocated (WH-203).
- Shipping of partial orders, invoice numbering, and the status and `shipped_on` updates.
- Pick-list walking order (WH-204), with PF before RS and odd and even aisles handled.
- Returns: the 30-day window (day 30 accepted, day 31 refused), perishable refused unless faulty, and over-return refused.
- Credit value from the invoice net (WH-208), 10% default fee (DR-7), no fee on faulty returns, and `CN-` numbering.
- Faulty goods go to `<lot>-QA` at `QA-01-01` (DR-9), and the original lot is unchanged.
- JsonStore reload keeps allocations, backordered and uom, and the sequences (WH-209). I checked this with open allocations, not only shipped ones.
- Quote CLI output, the omitted charge line, exit codes 0, 1 and 64, and the `products` and `price` output.
- WH-210 and WH-211 are not implemented.

**Could not check**

- The hidden tests are not available, so I could not run them.
- `depot/reports.py` has no documented rules, so I did not assess it.
- `Warehouse.release` is in the API list, but `docs/` gives it no behaviour beyond the name.

I wrote my scratch scripts to `/tmp/chk1/`. I ran Python with `-B` and `PYTHONDONTWRITEBYTECODE=1`, so the work directory was not changed.