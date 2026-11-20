## Round 1

I found one requirement the package does not fully meet, plus two ambiguous points I did not count as failures. The rest of the requirements I checked are met.

**Requirements checked: about 130.** I grouped them by source document: the reading rules in `docs/README.md`, the public API in `docs/api.md`, the rule files (catalog, units, stock, allocation, pricing, tax, customers, returns, cli), the decision log DR-2 to DR-9, and the issues WH-201 to WH-212. The visible suite passes (29 tests). I also ran about 80 behaviour probes against the code in `/tmp/probe_a/probe1.py` to `probe5.py`. These are outside the work directory.

**Requirements not met**

1. **Catalog sku must have no spaces.** `docs/catalog.md`, field table: "`sku` Upper-case code without spaces, unique in the catalogue." `depot/catalog.py` lines 11–14 only check for empty text and lower case. I ran `Catalog([Product("AB CD", "x", 100)])` and it was accepted. This is minor: the explicit refusal list in the same file does not name spaces.

**Ambiguous points, not counted as failures**

- `docs/cli.md` says "There is one `<SKU>` line per `--line`". A repeated SKU (`quote --line NAP-40=1 --line NAP-40=2`) returns exit code 1 with "appears twice", from `depot/service.py` lines 52–53. This matches the "names each sku once" rule for orders, so I did not count it.
- `depot/units.py` `check_quantity` refuses a whole-valued float such as `2.0`. `docs/units.md` only says that a number which is not a whole number raises. I did not count this.

**Checked and met (highlights)**

- DR-3 break table, DR-4/DR-8 charge (threshold 15000, charge 995), DR-7 restock fee (1000 bp), DR-9 bay `QA-01-01`, DR-2 upper-case and unique lot codes, DR-5 no pack rounding, DR-6 no zone priority.
- WH-201: `available` excludes QA and allocated stock, and replenishment uses it.
- WH-203: short stock backorders, partial status, partial shipping.
- WH-204: pick-list bay order is numeric and reverses in even aisles.
- WH-206: tax is worked out once per class, with the charge at standard.
- WH-207: the break and account discount apply in sequence.
- WH-208: faulty goods go to `-QA` quarantine, perishable non-faulty returns are refused, and credit uses the invoice net.
- WH-209: `JsonStore` round-trips allocations, unit, `backordered`, invoices and sequences; reopened stock is not double-allocated.
- WH-210 and WH-211 are not implemented, as required.
- WH-212: the `quote` CLI output, exit codes 0, 1 and 64, and the unchanged `products` and `price` commands.

**Not checked:** `release()` (only named in `api.md`), `depot/reports.py` (not in the documents), and byte-for-byte equality of the unchanged `products` and `price` output (there is no original to diff against).

**Side effect:** running the tests and probes created `depot/__pycache__/` (`*.cpython-314.pyc`) inside the work directory. I did not remove them.

## Round 2

I found no requirement that the package fails. I checked roughly 115 requirements from `docs/` and `issues/`, and I ran the probes outside the work directory (scratch scripts in `/tmp/probe_a/`). The 29 visible tests pass with `python3 -m unittest discover -s tests`.

**Requirements met (verified by running the code and recomputing by hand)**

- **Pricing (`docs/pricing.md`, DR-3, DR-4, DR-8, WH-207):** the break table (`depot/pricing.py`, `QUANTITY_BREAKS`) matches DR-3 and the break is judged on eaches. The account discount applies to the amount after the break. The small order charge is 9.95 below 150.00, is never discounted, and is taxed at standard. Examples checked: NAP-40 ordered as 13 inner packs gives 130 eaches and a 3% break; a 250 bp account discount on 14950 gives net 14139 and a 363-cent discount. The export order gives tax 0 with the charge kept. The TOM-25 case, DET-02 reduced rate and FLR-16 case quotes match.
- **Tax (`docs/tax.md`, WH-206):** tax is worked out once per class, and the charge goes into the standard sum. The quote and invoice totals match.
- **Units and CLI (`docs/units.md`, `docs/cli.md`, WH-202, WH-212):** EA, INNER and CASE work in any case, with the correct eaches. Bad units and non-whole quantities raise `ValidationError`. The `quote` output format, the omitted charge line, the exit codes 0, 1 and 64, and the `usage error` and `error:` messages all match.
- **Allocation (`docs/allocation.md`, WH-203, DR-6, WH-211):** shelf life is inclusive at the minimum, and 0 is honoured as a customer minimum. The sort is expiry first, then received date, then lot code. QA lots are excluded. Short lines backorder, status becomes `partial`, and partial orders ship. `ship_complete` raises `InsufficientStock` and keeps nothing. There is no zone priority.
- **Pick list (`docs/allocation.md`, WH-204):** PF before RS, aisles ascending, bays ascending in odd aisles and descending in even aisles, then sku and lot code. Checked on a mixed set of locations.
- **Stock (`docs/stock.md`, DR-2, WH-201):** lot codes are uppercased and duplicates are refused. The 14-day minimum on perishables raises `ShortDated` at 13 days and is accepted at 14. Expiry on a non-perishable product is refused. `available` excludes QA and allocated stock. Replenishment uses available stock, lists QA-only products, and skips `reorder_qty` 0. `adjust` refuses a count below the allocated eaches and keeps a lot counted at 0.
- **Returns (`docs/returns.md`, DR-7, DR-9, WH-208):** day 30 is accepted and day 31 raises `ReturnRefused`. Perishable non-faulty returns are refused. Credit value uses the invoice net pro rata (for example 9750 for 10 of 100 eaches at 97500 net). The fee is 10% by default, and 0 for a customer with `restock_fee_bp` 0. Faulty returns carry no fee and go to `<LOT>-QA` at `QA-01-01`. The original lot is unchanged, a second faulty return adds to the same quarantine lot, and the over-return limit is enforced. Credit notes are numbered CN-000001, CN-000002 and so on.
- **Storage (`docs/api.md`, WH-209):** after a `JsonStore` reload, allocations, line `uom` and `backordered`, invoices, credit notes, quarantine lots, the order status and the sequences all come back. A non-store file raises `StorageError`.
- **Excluded items (WH-210 wontfix, WH-211 superseded, DR-5):** a 7-each order stays 7 eaches. There is no zone-first allocation.
- **Constraints:** every class and method named in `docs/api.md` exists with the listed signature. All imports are standard library. The `docs/` and `issues/` files have modification times from before the work started (Nov 17), so they appear untouched.

**Not verified**

- "Existing behaviour the documents do not contradict must not change" for `products` and `price`. I have no baseline to compare against.
- The hidden tests, which I cannot see.

**Ambiguities, not reported as failures**

- `Warehouse.quote` and the CLI refuse a repeated sku with `ValidationError`. `docs/cli.md` says "one `<SKU>` line per `--line`". That reading is arguable because `docs/allocation.md` says each sku appears once only for orders, and `docs/api.md` says quote lines are "given as for place_order".
- A quantity of `2.0` (a float) is refused. `docs/units.md` says "not a whole number", so accepting it is arguable.

Relevant files: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-7gn2_xh2/work/depot/` (`pricing.py`, `tax.py`, `allocation.py`, `returns.py`, `inventory.py`, `picking.py`, `replenishment.py`, `storage.py`, `serialization.py`, `cli.py`, `config.py`).