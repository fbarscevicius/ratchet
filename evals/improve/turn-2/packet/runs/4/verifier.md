## Round 1

Checked against the documents and issues, the work meets almost every requirement. I found one clear violation (public argument names) and one probable gap (catalogue sku spaces).

**Requirements checked: 56.** Every rule, exception, amendment, format rule and excluded item from `docs/` and `issues/` that bears on the code was covered.

**Unmet requirements**

1. **Public argument names changed.** `docs/api.md` lines 3–5 say names, argument order and argument names "stay as they are". Lines 79–88 and 97–98 list `get_order(order_id)`, `allocate(order_id)`, `release(order_id)`, `pick_list(order_id)`, `ship(order_id)`, `invoice_for(order_id)`, `return_goods(order_id, lot_code, quantity, faulty=False)` and `credit_notes(order_id=None)`. In `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-_lq4sz5m/work/depot/service.py` lines 80–141, every one of these uses `order_id_` instead.
   - Observed: `inspect.signature` gives `get_order (self, order_id_)`, `ship (self, order_id_)`, `credit_notes (self, order_id_=None)`, and so on.
   - Calling `get_order(order_id=...)`, `credit_notes(order_id=None)` and `ship(order_id=...)` each raises `TypeError` (unexpected keyword argument 'order_id').

2. **Probable gap, lower confidence: catalogue sku without spaces.** `docs/catalog.md` line 8 says the sku is an "upper-case code without spaces", but the refusal list at lines 19–21 does not name spaces. `/…/work/depot/catalog.py` line 13 only checks for leading/trailing space and case.
   - Observed: `Catalog.add` accepts a product with sku `'A B'`. It refuses `'ab'`, as the docs require.

**Checked and met (evidence from running the code in a scratch directory)**

- Visible tests: `python3 -m unittest discover -s tests` gives 8 tests, all passing.
- Quantity breaks (DR-3): break is 0 for 0–119 eaches, 3% for 120–359, 5% for 360–719 and 8% for 720 or more.
- Inner-pack break: 12 INNER of NAP-40 gives 120 eaches, gross 13800, break 414, account discount 335, net 13051. The break is judged on eaches.
- Sequential discounts (WH-207): break is applied first, then the account discount on the post-break amount, with two rounded steps.
- Small order charge (DR-4, DR-8): 9.95 below 150.00, none at 150.00. Export customer: charge 995, tax 0, total 1110.
- Tax (`tax.md`): per-class rounding with the charge in standard. A three-class invoice gives 4523, matching my hand calculation.
- Allocation: lots sorted by expiry, then received date, then lot code. QA lots are excluded. Short stock gives `backordered` and status `partial`. A `ship_complete` customer gets `InsufficientStock` with nothing allocated and the order left open.
- Shipping: partial orders ship; invoice numbering is `INV-000001` and so on.
- Pick list: PF before RS, aisles ascending, bays reversed in even aisles (WH-204).
- Receiving: lot codes upper-cased and refused if reused; ShortDated below 14 days, 14 accepted; perishable/expiry rules.
- Stock levels: available excludes QA and allocated (WH-201); replenishment uses available.
- Returns: 30-day window (day 30 accepted, day 31 refused); perishable non-faulty refused (WH-208); credit value is net times quantity over invoice eaches, rounded (1230 for a discounted 13-each return); default fee 10% (DR-7), customer override of 0 honoured, faulty no fee; faulty goods go to `L1-QA` at `QA-01-01` (WH-208).
- Units: `case` and `INNER` accepted in any case, `PALLET`, 2.5 and 0 refused; case-only products refuse EA (CLI `FLR-16=2` gives an error).
- JsonStore: a reopened store keeps allocations, `uom`, `backordered` and the partial status; a non-store file raises `StorageError`.
- CLI `quote`: output format and the omitted charge line are correct; missing `--line` gives exit 64; bad `SKU=QTY` and unknown sku give exit 1.
- Excluded items: WH-210 (pack rounding) and WH-211 (pick-face-first) are not implemented. Standard library only. `QA-09-99` is not present.

**Checked by reading the code only, not executed**

- `adjust` (stock.md), `release`, `money.round_half_even` (the examples in README are right on paper), `CLI products`/`price` ("keep as it is"; no baseline to compare).
- `release` refuses `partial` orders. No document covers this, so I did not count it as a violation.

**Side effect of my checks**

My scenario imports created `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-_lq4sz5m/work/depot/__pycache__` (timestamp 13:04 today). I did not delete it because the task forbids changing the work directory. The scratch scripts I wrote are removed.

## Round 2

I checked 62 requirements and found no clear unmet requirement. Two behaviours are judgment calls the documents do not settle, and I list them separately below.

**Method.** I read every file in `docs/`, `issues/`, `README.md` and `depot/`, then wrote the requirements list. I checked each one by reading the code and by running probe scripts from `/tmp/chk1` (outside the work directory) with `PYTHONDONTWRITEBYTECODE=1`. The visible tests pass (8 of 8). I did not write any file in the work directory.

**Requirements checked, all met:**
- **Decision log:** DR-2 (lot codes unique across the warehouse, stored upper case), DR-3 (break table 120/360/720 at 3/5/8%), DR-4 with DR-8 (charge 995 below 15000 cents), DR-5 (no pack rounding; `whole_packs` is unused), DR-6 (allocation ignores zone), DR-7 (default restock fee 1000 bp, customer rate and faulty no-fee kept), DR-9 (`QA-01-01`, no `QA-09-99`).
- **Issues:** WH-201 (available excludes QA and allocated; replenishment uses available), WH-202 (INNER/CASE on orders and quotes), WH-203 (short stock, `backordered`, `partial`, partial orders ship), WH-204 (walk order), WH-205 (charge, tax on standard class), WH-206 (tax once per class), WH-207 (sequential discounts, current table), WH-208 (faulty to `-QA` lot, perishable refused, credit on net paid), WH-209 (JsonStore keeps allocations, uom and backordered), WH-210 not implemented, WH-211 not implemented, WH-212 (`quote` command).
- **Pricing and tax:** break judged on eaches; account discount on post-break amount; discount_cents is the sum; charge taxed at standard rate; export customers get tax 0 with the charge kept; half-even rounding.
- **Allocation:** QA excluded; shelf-life boundary inclusive; expiry, then received date, then lot code; ship-complete all-or-nothing with `InsufficientStock`; line order respected.
- **Shipping, returns and stock:** status checks, invoice numbers, return window (day 30 allowed, day 31 refused), perishable refusal, quantity limits, credit-note numbering, adjust rules.
- **Units and catalogue:** case-only rule, unit normalisation, `Catalog.add` refusals.
- **Storage:** JsonStore reopen keeps customers, lots, orders, allocations, invoices, credit notes and sequences. Invalid files raise `StorageError`.
- **CLI:** `quote` output format, omitted charge line, exit codes 0, 1 and 64; `products` and `price` unchanged.
- **API:** the names, signatures and fields in `docs/api.md` are present, and the frozen dataclasses are frozen.

**Judgment items (not clear violations):**
1. `release` refuses partial orders. `ValidationError: order SO-00002 is partial, nothing to release`, observed by calling `release` on a partially allocated order. `docs/allocation.md` and `docs/api.md` do not describe `release` at all, so I cannot say whether partial orders should be releasable. Code location: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-_lq4sz5m/work/depot/allocation.py` line 98.
2. A repeated SKU on a quote is refused. `quote --line OIL-05=1 --line OIL-05=2` returns `error: OIL-05 appears twice on the order`, exit 1. `docs/cli.md` says "There is one `<SKU>` line per `--line`, in the order given", while the one-sku-per-order rule sits under "Placing an order" in `docs/allocation.md` (line 8). The code is in `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-_lq4sz5m/work/depot/service.py` lines 52–53, reached through `_order_lines` for quotes too.

**Not checked:** the hidden tests themselves, and any behaviour not written in the documents, since I had no original version to compare against (the work directory is not a git repository).