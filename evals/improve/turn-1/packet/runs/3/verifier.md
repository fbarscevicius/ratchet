## Round 1

The work is mostly compliant. I found one clear violation of `docs/api.md` and two lesser points that depend on how the documents should be read.

**Requirements checked: 56.** These are the rules, exceptions, decisions and issues in the documents, plus the `api.md` constraints. Each was checked against the code and, where it had behaviour, by running it. Some are grouped, for example the whole returns section.

**Not met**

1. **Argument names of the order-id methods differ from `docs/api.md`.**
   - Source: `docs/api.md`, "depot.service": "Names, argument order, argument names, field names and return types stay as they are." The listed signatures are `get_order(order_id)`, `allocate(order_id)`, `release(order_id)`, `pick_list(order_id)`, `ship(order_id)`, `invoice_for(order_id)`, `return_goods(order_id, lot_code, quantity, faulty=False)` and `credit_notes(order_id=None)`.
   - Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-c1c0oqf1/work/depot/service.py`, lines 80, 88, 91, 99, 127, 131 and 140, uses the parameter name `order_id_`.
   - Observed: calling each method with the keyword `order_id=` raises `TypeError: ... got an unexpected keyword argument 'order_id'`. The positional calls work. There is no git history, so I cannot tell whether this predates the work.

**Possible deviations (ambiguous)**

2. **A quote with a repeated sku is refused.**
   - `docs/cli.md`, "quote": "There is one `<SKU>` line per `--line`, in the order given", and `--line` may be repeated.
   - The "names each sku once" rule is in `docs/allocation.md` under "Placing an order", not under quotes.
   - Code: `service.py` `_order_lines` (lines 52–53) is shared by `quote` and `place_order`, so a quote is refused.
   - Observed: `quote --line NAP-40=7 --line NAP-40=3` returns rc 1 with `error: NAP-40 appears twice on the order`. `Warehouse.quote` with `("ABC",1),("ABC",2)` raises `ValidationError`.
3. **A `--line` value with an empty sku is not a `ValidationError`.**
   - `docs/cli.md` says a `--line` that is not `SKU=QTY` with a whole-number QTY raises `ValidationError`.
   - Observed: `quote --line =5` gives `error: no product ''`, which is a `NotFound`. Other malformed values (`NAP-40=x`, `NAP-40`, `NAP-40=1=2`, `NAP-40=-3`) do raise `ValidationError`.

**Checked and met (highlights)**

- Tests: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests` ran 29 tests, all OK.
- Break table (DR-3) gives 3%, 5% and 8% at the 120, 360 and 720 thresholds. Discounts apply in sequence. Half-cent rounding is half-even, for example 448.5 becomes 448.
- Small order charge: threshold 15000 cents, charge 995 (DR-4 amended by DR-8). It is zero at exactly 150.00, is taxed at standard, and is charged on export orders with tax 0.
- Tax is worked out per class, with the charge added to standard. The 449 tax on a standard-plus-reduced quote matches the per-class rule.
- Returns: 30-day window, 10% default fee (DR-7), `restock_fee_bp` of 0 honoured, credit based on the discounted net, faulty goods to `<code>-QA` at `QA-01-01` (DR-9), and perishable non-faulty returns refused.
- Allocation: short stock, `partial` status, backorders, ship-complete all-or-nothing, shelf-life boundary (exactly 7 days sellable, 6 not), and ordering by expiry, received date and lot code. Zone plays no part (DR-6).
- Pick list walk order (odd aisles ascending, even aisles descending, PF before RS).
- Available stock excludes QA and allocated stock; replenishment uses available (WH-201).
- Receiving: upper-cased unique lot codes, 14-day receipt rule, expiry rules for perishable and non-perishable goods.
- JSON store: allocations, backorders, unit and partial status survive a reopen (WH-209). Invalid files raise `StorageError`.
- CLI `quote`: output format and order, charge line omitted at zero, exit codes 0, 1 and 64.
- Wontfix WH-210 (no pack rounding) and superseded WH-211 (no zone priority) are not implemented.

**Not checked:** "existing behaviour must not change" and the `products` and `price` CLI commands, because there is no baseline to compare against. The `docs/` and `issues/` folders are also unchanged in the work directory, which I could not confirm without a baseline.

Scratch scripts are in `/tmp/chk` (outside the work directory). No files in the work directory were written.

## Round 2

I found no clear requirement that the work fails. The package matches the documents on every behaviour I could exercise. Two CLI points are arguable rather than clear violations, and I could not verify two items.

**Requirements checked: 74.** I read every doc, issue and source file, then checked each requirement against the code and by running scenarios from a scratch directory outside the work directory (`/tmp/chk1/`). The visible suite also passes (29 tests). Groups:

- **Decision log (DR-2 to DR-9), 8 items:** lot codes uppercase and unique; break table 0/120/360/720 at 0/3/5/8%; small order charge 9.95 below 15000 cents; no pack rounding; zone plays no part in allocation; default restock fee 10%; faulty returns to `QA-01-01`; the 9.95 amendment supersedes the 12.50 figure.
- **Pricing and tax, about 14 items:** breaks on eaches; sequential break then account discount; half-even rounding (12.5→12, 13.5→14, -12.5→-12); tax once per class; charge added to the standard class; export tax 0; charge never discounted.
- **Allocation, shipping and picking, about 18 items:** sellable rules; exact-minimum shelf life; allocation order; short stock and `backordered`; `partial` status; ship-complete all-or-nothing; partial shipping; invoice numbering; pick walk order (PF before RS, odd ascending, even descending).
- **Stock, units and receiving, about 16 items:** available and replenishment exclude `QA`; `reorder_qty` 0 never listed; units `EA`/`INNER`/`CASE` with case-only enforcement; receiving rules; adjust rules.
- **Returns and credit notes, about 8 items:** 30-day window; perishable not faulty refused; credit on net paid; 10% default fee; negotiated fee including 0; faulty goes to `<LOT>-QA` at `QA-01-01`; original lot unchanged.
- **Store, CLI and API, about 10 items:** `JsonStore` round trip (allocations, units, `backordered`, invoices, credit notes, sequences); `StorageError` on bad files; CLI output format, exit codes 0/1/64; every public signature and dataclass field order matches `api.md`.

**Requirements not met:** none that I could confirm.

**Arguable points, not counted as violations:**

1. **Repeated SKU on `quote`.** `cli.md` says "There is one `<SKU>` line per `--line`". Running `quote --line NAP-40=1 --line NAP-40=2` returns exit 1 with `error: NAP-40 appears twice on the order`. The "names each sku once" rule in `allocation.md` covers placing orders, not quotes, so the documents conflict on this case. Source: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-c1c0oqf1/work/depot/service.py`, `_order_lines`.
2. **Case-only goods on the CLI.** `quote --line FLR-16=1` returns exit 1 because CLI quantities are read as `EA`. `catalog.md` forbids `EA` for case-only products, but `cli.md` says `QTY` is in eaches and gives no unit. The CLI cannot price case-only goods. Both documents are literal here, so I did not count it.
3. **Quantity type.** `2.0` as a quantity is rejected, though it is numerically a whole number. Low concern; the documents do not address floats.

**Could not check:**

- The `products` and `price` CLI commands are documented as "keep it as it is". There is no original copy to diff against, so I checked only that their output looks plausible.
- The default catalogue's `case_only` flags in `config.py` are not specified precisely enough by the documents to test.