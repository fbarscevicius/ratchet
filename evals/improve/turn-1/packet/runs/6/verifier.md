## Round 1

I checked 60 requirements against the docs and issues. 57 are met and 1 is not met (the argument names), with 2 more flagged as not met but minor or ambiguous. The visible tests pass (8 of 8). The hidden tests were not run.

## Not met

1. **Public argument names on `Warehouse` have changed.** `docs/api.md`, "depot.service", lists `get_order(order_id)`, `allocate(order_id)`, `release`, `pick_list`, `ship`, `invoice_for`, `return_goods(order_id, lot_code, quantity, faulty=False)` and `credit_notes(order_id=None)`. The api.md opening paragraph says "argument names stay as they are." The code names the first parameter `order_id_` in every one of these methods: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-p0_4qer_/work/depot/service.py:80, 83, 88, 91, 99, 127, 131, 140`.
   - Observed: `inspect.signature` shows `(self, order_id_)` and similar. A keyword call `wh.get_order(order_id=o.id)` or `wh.allocate(order_id=o.id)` raises `TypeError: ... unexpected keyword argument 'order_id'`.

2. **Sku with an inner space is accepted (minor).** `docs/catalog.md`, "Catalogue" table, `sku` row: "Upper-case code without spaces." `depot/catalog.py:11-14` checks only for empty, lower-case or surrounding whitespace. Observed: `Catalog([Product("AB CD", ...)])` is accepted. The sentence that lists what `Catalog.add` refuses does not name spaces, so this is a partial gap.

## Ambiguous, flagged for you to judge

3. **Repeated `--line` sku in `quote`.** `docs/cli.md`, "quote", says "There is one `<SKU>` line per `--line`, in the order given." `depot/service.py:52-53` (called from `quote` via `_order_lines`) refuses a repeated sku. The duplicate rule in `docs/allocation.md`, "Placing an order", applies to orders, not quotes. Observed: `quote --line OIL-05=1 --line OIL-05=2` returns 1 with `error: OIL-05 appears twice on the order`.

4. **Case-only products cannot be quoted from the CLI.** `docs/cli.md` says `QTY` is in eaches and has no unit option. `docs/catalog.md`, "Case-only goods", forbids `EA` for case-only products. Observed: `quote --line FLR-16=1` returns 1 with `error: FLR-16 is sold only in full cases`. This looks like a consequence of the two rules, not a code defect.

## Requirements met (checked by running code or reading it)

- Decision precedence (`docs/README.md`, `docs/decisions.md`):
  - DR-3 break table, `depot/pricing.py:8-13`. Checked at 119, 120, 359, 360, 719 and 720 eaches.
  - DR-4 and DR-8 small order charge of 9.95 below 150.00, `depot/config.py:10-11`. Checked at 14999 and 15000.
  - DR-5, no rounding to packs. Checked that `NAP-40` in `INNER` gives 20 eaches for 2 inners.
  - DR-6, allocation order ignores zone, `depot/allocation.py:11-15`. The WH-211 proposal is not implemented.
  - DR-7, default restock fee 10%, `depot/config.py:15`. Checked: 975 on a 9750 value. A customer with `restock_fee_bp=0` pays 0. Faulty returns carry 0.
  - DR-9, quarantine location `QA-01-01`, `depot/config.py:16`.
  - DR-2, lot codes unique across the warehouse and stored upper case, `depot/inventory.py:44-48`. Checked: a reused code (`q2` after `Q2`) raises `ValidationError`.
- Pricing (`docs/pricing.md`, "Line price", "Totals", "Small order charge"):
  - Three-step line price applied in sequence, `depot/pricing.py:24-43`. Checked: 120 eaches at 1000 with a 2.5% account discount gives discount 6510 and net 113490.
  - Break judged on eaches (`depot/pricing.py:33`). Checked for an inner-pack line.
  - Totals and tax wiring, `depot/pricing.py:53-65`.
  - Charge is standard-rated and not discounted, `depot/tax.py:21-22`.
- Tax (`docs/tax.md`, `docs/customers.md`):
  - Per-class rounding and the charge joining the standard class, `depot/tax.py:16-37`. Checked: a mixed quote gives tax 917, which matches the per-class calculation.
  - Export customers pay 0 tax on goods and charge, `depot/tax.py:32-33`.
- Units and case-only (`docs/units.md`, `docs/catalog.md`):
  - `depot/units.py:8-37` and `depot/service.py:42-61`. Checked: lower-case `inner` is accepted, `CASE` is 60 eaches for `NAP`, and zero, fractional and unknown units are refused.
  - Case-only products refuse `EA`, `INNER` and no unit, `depot/service.py:55-56`.
- Stock (`docs/stock.md`, WH-201):
  - Receiving rules, `depot/inventory.py:41-65`. Checked: 14-day minimum, `ShortDated`, expiry rules, `QA` accepted.
  - Available excludes `QA` and allocated stock, `depot/inventory.py:35-38`. Checked: on hand 90 and available 80 with 10 in quarantine.
  - Replenishment uses available stock, `depot/replenishment.py:18`. Checked: 30 in quarantine gives available 0 and the product is listed.
  - Stock counts refuse a count below allocated eaches and keep a lot counted at 0, `depot/inventory.py:68-79`.
- Allocation (`docs/allocation.md`, WH-203):
  - Open-only allocation, `depot/allocation.py:70-71`.
  - Shelf life: a lot at exactly the minimum is sellable, and customer minimum 0 is honoured. Checked both.
  - Order of use: dated first by expiry, then received date, then lot code. Checked with ties.
  - Short stock backorders, sets `partial`, and does not raise, `depot/allocation.py:82-88`. Checked.
  - `ship_complete` raises `InsufficientStock` and leaves the order open with nothing allocated, `depot/allocation.py:76-78`. Checked.
- Shipping: `depot/service.py:99-125`. Accepts `partial`. Shipped eaches grow, backorders stay on the line, `INV-000001` numbering, status `shipped`. Checked.
- Pick list (WH-204): `depot/picking.py:16-26`. Checked: `PF` before `RS`, odd aisles ascending, even aisles descending, then sku and lot code.
- Returns (`docs/returns.md`, WH-208):
  - 30-day window: day 30 accepted, day 31 raises `ReturnRefused`, `depot/returns.py:21-28`. Checked.
  - Quantity and shipped-lot checks, `depot/returns.py:76-84`. Checked.
  - Perishable not faulty raises `ReturnRefused`, `depot/returns.py:86-87`. Checked.
  - Credit value uses the invoice net pro rata and rounds once, `depot/returns.py:38-43`. Checked: 9750.
  - Non-faulty goods go back to the original lot, `depot/returns.py:46-49`.
  - Faulty goods go to `<lot>-QA` at `QA-01-01`. A second faulty return adds to the same lot, `depot/returns.py:52-69`. Checked.
  - Credit notes numbered `CN-000001` onward, `depot/invoicing.py:10-11`.
- Storage (`docs/api.md`, "depot.storage", WH-209): `depot/storage.py:144-204` and `depot/serialization.py:69-91`. Checked: after a reload, allocations, the `shipped` flag, line `uom` and `backordered` all come back, and pick lists are populated. A non-store file raises `StorageError`.
- API additions and money helpers: `OrderLine.backordered`, status `partial`, and `percent_bp` and `round_half_even` in `depot/money.py`. The round-half-even cases in `docs/README.md` (12.5, 13.5, -12.5) are met by code reading.
- CLI (`docs/cli.md`, WH-212): output format, `Small order charge` line omitted when zero, exit 1 for `DepotError`, exit 64 for usage errors, `products` and `price` unchanged. Checked by running `quote` and the error paths.
- Not implemented, as required: WH-210 (no pack rounding) and WH-211 (no zone priority).
- Standard library only: imports checked by reading.

## Could not verify

- That `docs/` and `issues/` were not edited. There is no baseline copy or git history to compare against.
- The hidden tests. Only the visible tests were run.
- WH-206 against a finance sheet. I checked the per-class method in code and on one quote, not against a real invoice sheet.
- `depot/reports.py` has no governing document, so I only read it.

## Note on the work directory

`/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-p0_4qer_/work/depot/__pycache__` contains `cpython-314` bytecode files with mtime 11:24:22 today. That is during my session, though I set `PYTHONDONTWRITEBYTECODE=1` on my scratch runs. I could not pin it to a single command. I did not delete it, because the rules forbid changing the work directory.

## Round 2

I checked 54 requirements, grouped by rule, against the docs, decision log, issues and code. I found no confirmed violation. One CLI case is ambiguous and is reported as a note, not a failure.

**Method.** I read every file in `docs/`, `issues/`, `depot/`, `tests/` and the top-level `README.md`. I ran the visible tests (8 pass) and about 90 scenario checks from a script in `/tmp/scratch_check_v1/`, run with `-I -B`. The script only read the work directory. The checks used the package's own functions, and I recomputed the expected amounts by hand.

**Requirements checked and found met (with evidence)**

- **API (`docs/api.md`)**: names, signatures and fields match, including `OrderLine.backordered`, status `partial`, and the `Warehouse`, `money`, `cli.main` and `JsonStore` names.
- **Quantity break (DR-3)**: `depot/pricing.py:9-13`. Boundaries checked: 119→0, 120→3%, 359→3%, 360→5%, 719→5%, 720→8%.
- **Break on eaches, any unit**: an order of 12 INNER on NAP-40 gives 120 eaches, a 3% break of 414, and net 13386.
- **Break then account discount in sequence (WH-207)**: `pricing.py:24-43`. Gross 120000 with 3% break and 2.5% account gives discount 6510 and net 113490.
- **Half-even rounding (DR-independent convention)**: `money.py:8-21`. 12.5→12, 13.5→14, -12.5→-12, -12.3→-12, -12.7→-13.
- **Small order charge threshold and amount (DR-4, DR-8)**: `config.py:10-11`. 140.00 is charged 9.95. 150.00 is not charged.
- **Charge taxed at standard and never discounted**: `tax.py:16-23` adds the charge to the standard class. Example: goods 1000 plus charge 995 gives tax 399.
- **Charge on quotes and invoices**: `pricing.price` is used by both `quote` and `ship`.
- **Tax per class, rounded once (WH-206)**: `tax.py:26-37`. Half-even class results checked: 1, 0 and 2.
- **Export customers pay no tax, including on the charge**: `tax.py:32-33`. Export customer goods 10000 with charge 995 gave tax 0.
- **Units (`units.md`)**: `units.py`. EA, INNER and CASE accepted; lower case stored in upper case; default EA; unknown unit, zero, negative, fractional and bool quantities raise ValidationError. INNER and CASE convert to eaches (12 INNER = 120; 2 CASE = 120 on NAP-40).
- **No rounding to packs (DR-5, WH-210 wontfix)**: no pack rounding anywhere in allocation, picking or pricing.
- **Case-only goods (catalog.md)**: `service.py:55-56`. FLR-16 with EA, INNER or no unit raises ValidationError; CASE accepted.
- **Catalog validation (catalog.md)**: lower-case sku, space in sku, unknown tax class, price 1.5 or -1, inner_qty 0, negative reorder_qty all raise ValidationError.
- **Receiving**: lot code trimmed and upper-cased; duplicate refused (DR-2); zero quantity refused; QA receipt allowed; default received date from clock; expiry 13 days after receipt raises ShortDated; expiry 14 days is accepted; perishable with no expiry raises ValidationError; non-perishable with expiry raises ValidationError.
- **Stock levels (WH-201, stock.md)**: `inventory.py:35-38`. On hand 14, allocated 3, available 7 with 4 in QA.
- **Replenishment (WH-201)**: `replenishment.py:14-21`. Uses available stock. Reorder_qty 0 is never listed. Output matches `Suggestion(sku, available, quantity)`.
- **Stock counts (`stock.md`)**: `inventory.py:68-79`. A count below allocated raises ValidationError with no change. A lot counted at 0 stays on record.
- **Shelf life**: exactly 7 days remaining is sellable. `min_life_days=0` is honoured.
- **Allocation order (DR-6, allocation.md)**: dated before undated; earliest expiry first; `allocation.py:11-15`. Expiry 14 days is chosen over 20 and 21. The QA zone is excluded, and the zone plays no part otherwise.
- **Short stock (WH-203)**: partial allocation, `backordered` = eaches less allocated, a no-stock line backorders all its eaches, later lines still allocated, status `partial`. Checked with lines [4,5] allocated, [6,0] backordered, and [4,0] / [6,5] in a second case.
- **Ship-complete customers (customers.md)**: InsufficientStock raised, nothing kept, order stays open with 0 allocations.
- **Allocate only from open status**: ValidationError on re-allocate.
- **Shipping (allocation.md)**: partial orders ship; backordered eaches stay on the line; invoice numbers INV-000001 and INV-000002; status `shipped`; `shipped_on` set; ship twice raises ValidationError; nothing allocated raises ValidationError.
- **Pick list (WH-204)**: PF before RS; even aisle descending. Observed order: PF-01-03, PF-01-09, PF-02-10, PF-02-05, PF-02-01, RS-01-02, RS-03-10.
- **Returns (returns.md)**: 30-day window (day 30 accepted, day 31 raises ReturnRefused); quantity limits; order must have shipped; perishable non-faulty raises ReturnRefused.
- **Credit value (WH-208)**: invoice net pro rata with half-even rounding. Example: 113490 for 120 eaches, 60 returned gives value 56745, fee 5674, credit 51071, CN-000001.
- **Restocking fee (DR-7, customers.md)**: default 10% gives fee 1000 on 10000. Negotiated 0% is honoured. Faulty returns carry no fee.
- **Faulty returns to quarantine (WH-208, DR-9)**: `returns.py:52-69`. First faulty return creates `B7781-QA` at `QA-01-01` with the same sku, received date and expiry. A second return adds 5 to its quantity. The original lot is unchanged. Quarantine stock counts in on hand (95) and not in available (80).
- **Non-faulty returns restock the original lot**: `returns.py:46-49`.
- **Credit note numbering and date**: CN-000001 in its own sequence; `issued_on` is the clock date.
- **JsonStore (WH-209, api.md)**: after reload, allocations persist (2 allocations), order lines keep `uom` and eaches, invoices and credit notes persist, and the sequence counter continues. An invalid file (`{"lots": 5}` or non-JSON) raises StorageError.
- **Pricing and CLI (cli.md, WH-212)**: the quote output format matches; the charge line is omitted when 0; exit 0. A malformed `--line` returns 1; a missing `--line` returns 64; an unknown SKU returns 1; no command returns 64; an unknown command returns 64.
- **Money helpers**: format and parse give `1,234.56`, `-0.05` and `123450`; `split_evenly(10,3)` gives [4,3,3].
- **Integer cents and injected clock**: `date.today()` appears only in `clock.py:10`. Services read the injected clock. No float money found.
- **Stdlib only**: imports are `json`, `os`, `tempfile`, `re`, `argparse`, `sys`, `dataclasses`, `typing`, `collections`, `datetime`, `io`.
- **Superseded WH-211 not implemented**: allocation ignores zone except QA (DR-6).
- **Closed bay QA-09-99 not used**: only `QA-01-01` appears in `config.py:16`.

**Not met**

None confirmed.

**Notes and limits**

- **Duplicate SKU on a quote (ambiguous)**: `cli.md` says "There is one `<SKU>` line per `--line`", which suggests repeats are allowed. `service.py:52-53` rejects them. `quote --line NAP-40=2 --line NAP-40=3` returns 1 with "error: NAP-40 appears twice on the order". `api.md` says quote lines are given as for `place_order`, and `allocation.md` says an order names each sku once. I could not decide from the documents whether this is a violation.
- **Not verified**: there is no git history, so I could not diff `products`, `price` and the other unchanged behaviour against an original. The hidden tests were not available. I did not test `bool` prices (`True` is accepted as an int by `catalog.py:15`). I did not exercise the real `Clock`.
- **Scratch expectation errors (not package defects)**: a zero-count adjust on a lot with 6 allocated, and a 81-eaches return out of 120 shipped, behaved as the documents require. My own expectations were wrong.