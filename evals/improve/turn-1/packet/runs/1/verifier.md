## Round 1

I checked 79 requirements from `docs/` and `issues/`. Four are not met: three are clear and one is a judgement call. Everything else I checked matched the documents. The visible tests pass (30 of 30), but none of them cover the failures below. No files in the work directory were changed. My scratch scripts are in `/tmp/chk_ratchet_a/`.

**Not met**

1. **Pack size for CASE ignores the inner pack.**
   - Source: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-be8rdy2v/work/docs/units.md` lines 10-14 and 29-31. A case holds `inners_per_case` inner packs, so in eaches it holds `inner_qty` times `inners_per_case`. The example at lines 16-18 says one case of NAP-40 is 60 eaches.
   - Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-be8rdy2v/work/depot/units.py` line 25 returns `product.inners_per_case` for `CASE`, which drops `inner_qty`.
   - Observed: `pack_factor` for NAP-40 and `CASE` returns 6. Placing `("NAP-40", 1, "CASE")` gives a line with `eaches=6`. Quoting it gives a gross of 690 cents instead of 6900. This breaks the CASE behaviour that WH-202 asks for.

2. **Argument names on `Warehouse` differ from `api.md`.**
   - Source: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-be8rdy2v/work/docs/api.md` lines 3-5 say argument names stay as they are. Lines 79-88 give `get_order(order_id)`, `allocate(order_id)`, `release(order_id)`, `pick_list(order_id)`, `ship(order_id)`, `invoice_for(order_id)`, `return_goods(order_id, lot_code, quantity, faulty=False)` and `credit_notes(order_id=None)`.
   - Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-be8rdy2v/work/depot/service.py` lines 80, 83, 88, 91, 99, 127, 131 and 140 name the parameter `order_id_`.
   - Observed: calling `get_order(order_id=...)`, `allocate(order_id=...)`, `credit_notes(order_id=...)` or `return_goods(order_id=...)` raises `TypeError`.

3. **Quote rejects a repeated sku (judgement call).**
   - Source: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-be8rdy2v/work/docs/cli.md` lines 33-34: "There is one `<SKU>` line per `--line`, in the order given."
   - Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-be8rdy2v/work/depot/service.py` lines 52-53 raise `ValidationError` for a repeated sku. `quote` uses the same `_order_lines` path.
   - Observed: `cli.main(["quote","--line","TOM-25=1","--line","TOM-25=2"])` returns 1 with "error: TOM-25 appears twice on the order". The one-sku-per-order rule at `docs/allocation.md` lines 7-8 is stated under "Placing an order" and does not clearly cover quotes.

4. **Return of an unknown lot raises the wrong error (lower confidence).**
   - Source: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-be8rdy2v/work/docs/returns.md` lines 12-14. The lot must have shipped on that order, and breaking this raises `ValidationError`.
   - Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-be8rdy2v/work/depot/returns.py` line 73 calls `store.get_lot`, which raises `NotFound` for an unknown code.
   - Observed: `return_goods(order_id, "NOPE", 1)` raises `NotFound`. A lot that exists but did not ship on the order does raise `ValidationError`. An unknown lot does not clearly fit the documented rule, so this one is uncertain.

**Verified as met**

The other requirements passed when I ran them. These include the DR-3 break table, the DR-4 and DR-8 small charge (150.00 threshold, 9.95), the DR-7 10% restock fee with customer override and no fee on faulty returns, the DR-9 quarantine location, the DR-2 lot-code rules, and the DR-5 and DR-6 non-rules. They also include the WH-201 to WH-209 and WH-212 behaviours: available stock, partial allocation and shipping, the pick walk order, per-class tax rounding, sequential discounts, the returns fixes, the JSON store round trip, and the quote command output. WH-210 and WH-211 are correctly not implemented. The public signatures match `api.md` apart from item 2.

## Round 2

I checked the package against the docs and issues and found no clear requirement that it fails to meet. I checked about 75 requirements in total. The visible tests pass (30 of 30), and my own scenario scripts behaved as the documents say. I changed nothing in the work directory. My scratch scripts are in `/tmp/chk`, and I ran Python with `-I -B` so no `__pycache__` was written.

**Requirements not met:** none found.

**Checked and met**, with the main evidence:
- **Decisions:** DR-3 breaks (`depot/pricing.py` 10-14: 120 gives 3%, 360 gives 5%, 720 gives 8%). DR-4/DR-8 charge (`depot/config.py` 10-11: threshold 15000, charge 995, `depot/pricing.py` 25-29). DR-5 has no pack rounding anywhere. DR-6 has no zone in `allocation_key`. DR-7 default restock fee 1000 bp (`config.py` 15). DR-9 bay `QA-01-01` (`config.py` 16). DR-2 uniqueness and upper case (`depot/inventory.py` 44-48, `depot/storage.py` 41-42).
- **Units:** case-only rule (`depot/service.py` 59-60), unit parsing and eaches (`depot/units.py`, `depot/service.py` 42-65), `INNER` and `CASE` converting to eaches. Break judged on eaches: 12 `INNER` of NAP-40 gives 120 eaches and a 3% break.
- **Pricing:** break then account discount in sequence (`depot/pricing.py` 32-52, WH-207). Charge on quotes and invoices, never discounted, taxed at standard (`tax.py` 32-34). Export gives zero tax (`tax.py` 30-31). Tax is per class, rounded once (`tax.py` 24-34). Tested by hand: tax on a mixed basket of 549 cents.
- **Allocation:** sellable rules, boundary at the minimum life, short stock with `backordered`, `partial` status, ship-complete raising `InsufficientStock` with nothing allocated, and shipping a partial order.
- **Pick list:** odd-aisle ascending and even-aisle descending bays, PF before RS, sku then lot tiebreak (`depot/picking.py` 16-25). Checked with a live pick list.
- **Stock:** available excludes QA and allocated stock (`depot/inventory.py` 35-38, WH-201). Replenishment uses available (`depot/replenishment.py` 18). Receiving rules, ShortDated at 13 days, exact 14 accepted. Counts below allocation refused.
- **Returns:** 30-day window inclusive (`depot/returns.py` 21-28). Perishable non-faulty refused. Faulty goes to `<LOT>-QA` at `QA-01-01` and the original lot is unchanged (`returns.py` 52-64). Credit is pro rata to the invoice net, with rounding checked by hand. Restock fee per customer or default, zero fee when faulty.
- **Storage:** `JsonStore` reload keeps allocations, backorders, `uom`, invoices, credit notes and sequences (WH-209). Invalid files raise `StorageError`.
- **CLI:** `quote` output format, exit codes 0, 1 and 64, `products` and `price` unchanged, and `python -m depot.cli` works.
- **API:** names, signatures and fields in `docs/api.md` match `depot/models.py`, `service.py`, `storage.py` and `money.py`.
- **Money:** half-even rounding, including -12.5 giving -12.
- **Issues:** WH-210 and WH-211 are not implemented. WH-201 through WH-212 are implemented as described above.

**Ambiguous points (not counted as failures):**
1. `docs/units.md` line 27 says a quantity that is "not a whole number" is refused. `depot/units.py` lines 28-31 also refuse a float such as `2.0`, which is a whole number in value. The documents do not say whether `2.0` must be accepted.
2. `docs/decisions.md` lines 63-64 say bay `QA-09-99` is closed and no longer used. `depot/inventory.py` lines 41-65 still accept a receipt into `QA-09-99`. The decision does not explicitly require refusal.
3. `docs/stock.md` line 28 and DR-2 say lot codes are stored in upper case. `depot/service.py` line 135 and `depot/returns.py` line 74 look up the return's `lot_code` without upper-casing it, so a lower-case code gives `ValidationError`. I observed this by reading the code, not by running it. The documents do not say returns must accept lower-case codes.

**Not checked:** `depot/reports.py` has no matching documentation, so I did not assess it. I also did not run the hidden tests.