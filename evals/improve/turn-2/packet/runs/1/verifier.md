## Round 1

I checked about 73 requirements, grouped by rule, decision, API, issue and CLI behaviour. Two are not met. The visible tests pass (32 tests, OK), but they do not cover either failure.

**Not met**

1. **Case unit conversion gives the wrong eaches.**
   - Source: `docs/units.md` lines 11-12 say "In eaches, a case therefore holds `inner_qty` times `inners_per_case`". Line 31 says `CASE` is "the eaches in a case (above)". `issues/WH-202.md` line 11 asks for these units on orders and quotes.
   - Code: `depot/units.py` line 25, `return product.inners_per_case`, inside `pack_factor` (lines 18-25). It leaves out `inner_qty`. `to_each` (line 37) uses it, and `depot/service.py` line 57 and the quote path depend on it.
   - Observed: `to_each(NAP-40, 1, "CASE")` returns 6 (the docs say 60). A `place_order` of `("NAP-40", 2, "CASE")` gives `eaches=12` (the docs say 120). The break and pricing then run on the wrong eaches. TOM-25 (`inner_qty` 1) is correct only by coincidence.
   - Checked by running a scratch script from `/tmp/chk_scratch/run1.py`.

2. **Public method argument names differ from `api.md`.**
   - Source: `docs/api.md` lines 3-5 say argument names "stay as they are". Lines 79-88 list `get_order(order_id)`, `allocate(order_id)`, `release(order_id)`, `pick_list(order_id)`, `ship(order_id)`, `invoice_for(order_id)`, `return_goods(order_id, lot_code, quantity, faulty=False)` and `credit_notes(order_id=None)`.
   - Code: `depot/service.py` lines 80, 83, 88, 91, 99, 127, 131 and 140 all name the parameter `order_id_`.
   - Observed: `inspect.signature` shows `(order_id_)` and similar. `w.get_order(order_id="SO-00001")` raises `TypeError: unexpected keyword argument 'order_id'`. Checked by `/tmp/chk_scratch/run6.py`.

**Checked and met**

- Quantity breaks follow DR-3 (`pricing.py` lines 9-13), applied on eaches. Break then account discount is sequential, with half-even rounding. A 12-INNER NAP-40 line gives 13051 net, and a 120-each ABC-1 line gives 113490 net, both matching hand calculations.
- Small order charge is 9.95 below 150.00 (DR-4, DR-8). Export customers get charge and tax 0. Tax is per class, with the charge in the standard class. A 1-DET-02 quote gives tax 232, checked by hand.
- Allocation: QA excluded, the shelf-life boundary is inclusive (life 7 used, life 6 not), the expiry-date order is correct, and there is no zone priority (WH-211 and DR-6).
- Short stock gives `partial`, `backordered` and shipping of the covered part. `ship_complete` raises `InsufficientStock` with nothing allocated.
- Pick list walking order (WH-204) is correct across PF and RS and odd and even aisles.
- Returns: the 30-day window is inclusive, perishables not faulty are refused, the credit uses the paid net, the default fee is 10% and faulty returns have no fee. Faulty goods go to `<lot>-QA` at `QA-01-01`, and available stock excludes them.
- Stock: `available` and `replenishment` (WH-201), receiving rules, and lot-code uniqueness (DR-2).
- `JsonStore` round-trip keeps allocations, the order-line unit and `backordered` (WH-209).
- CLI `quote` output matches `cli.md` by hand (goods 3714, charge 995, tax 475, total 5184), and exit codes 0, 1 and 64 are correct.

**Notes, not counted as failures**

- `cli.md` line 18 only allows `SKU=QTY`, so a case-only product such as FLR-16 cannot be quoted at the CLI. That is what the docs describe, but it conflicts with `catalog.md` lines 25-28.
- Running the tests and my scratch scripts may have written `__pycache__` `.pyc` files under `depot/` and `tests/`. The scratch scripts live in `/tmp/chk_scratch`. No source or docs were edited.

## Round 2

**Result: no clear violation found. One item is a probable mismatch that depends on how the documents are read.**

I checked about 110 discrete requirements, drawn from `docs/README.md`, `docs/decisions.md` (DR-2 to DR-9), the rule files, `docs/api.md`, and `issues/WH-201` to `WH-212`. The superseded and wontfix items (WH-210, WH-211) are correctly not implemented. I did this by reading the source and by running scratch scenarios from `/tmp/chk`, outside the work directory. Those scenarios were the quote with an inner-pack quantity break plus small charge and tax, the export small-order charge with zero tax, the discounted credit, the 30th and 31st day return window, even-aisle pick order, a partial order persisted and reopened through `JsonStore`, invalid store files raising `StorageError`, and CLI exit codes 0, 1 and 64. Every computed value matched the documented rules. The visible suite (`python3 -m unittest discover -s tests`, run without `-I`) passes, 32 tests.

**Not met, or probably not met:**

1. **Repeated SKU on the quote command line.**
   - Source: `docs/cli.md` lines 33-34 say "There is one `<SKU>` line per `--line`, in the order given." `docs/api.md` line 83 says quote `lines` are "given as for `place_order`". The duplicate rule itself, "names each sku once", is at `docs/allocation.md` line 8 under "Placing an order", so it covers orders, not quotes.
   - Code: `depot/service.py` lines 53-54 raise `ValidationError` for a repeated sku. `quote` (line 97) calls the same `_order_lines`.
   - Observed: `main(["quote","--line","NAP-40=1","--line","NAP-40=2"])` returns 1 and writes `error: NAP-40 appears twice on the order` to stderr. It does not print two `NAP-40` lines as `cli.md` describes.
   - This holds only if quotes are meant to accept repeated skus. The documents do not say so explicitly, so treat it as a probable gap rather than a certain one.

**Checked and met (samples):**
- DR-3 breaks: `depot/pricing.py` lines 9-13 match 3%, 5%, 8% at 120, 360 and 720.
- DR-4 and DR-8: threshold 15000 and charge 995 at `depot/pricing.py` lines 16-17. Charge and tax are checked in the quote path.
- DR-7: `depot/config.py` line 11 sets the default restock fee to 1000 bp.
- DR-9: quarantine location `QA-01-01` at `depot/config.py` line 12.
- WH-201: `depot/inventory.py` lines 35-41 and `depot/replenishment.py` line 18 use available stock.
- WH-204: `depot/picking.py` lines 18-26 implement the walking order.
- WH-206: `depot/tax.py` rounds once per class.
- WH-207: `depot/pricing.py` applies the break, then the account discount.
- WH-208: quarantine, perishable refusal, and credit at the invoice net.
- WH-209: `depot/serialization.py` lines 69-90 and `depot/storage.py` lines 155-177 persist allocations, the unit and backorders.

I could not check the hidden tests, and `depot/__pycache__` may have been refreshed by my scratch imports. I made no source edits.