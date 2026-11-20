## Round 1

I checked about 64 requirements, grouped below. Most are met. One is clearly not met: the public argument names differ from `docs/api.md`. Two smaller points are noted at the end.

Nothing in the work directory was changed. I ran Python with `-B`, and the work directory has no `__pycache__`. My scratch scripts lived in `/tmp` and have been removed.

## Not met

**1. Public argument names changed from `docs/api.md`.**
- Source: `docs/api.md` lines 3-5 say "Names, argument order, argument names, field names and return types stay as they are." Lines 79-88 give the signatures with `order_id`, e.g. `allocate(order_id)`, `return_goods(order_id, lot_code, quantity, faulty=False)`, `credit_notes(order_id=None)`.
- Expected: the first parameter of these methods is named `order_id`.
- Observed: the parameter is named `order_id_` in `get_order`, `allocate`, `release`, `pick_list`, `ship`, `invoice_for`, `return_goods` and `credit_notes` (`order_id_=None`).
- Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-iuym0gau/work/depot/service.py` lines 80, 83, 88, 91, 99, 127, 131 and 140. The rename probably avoids shadowing the `order_id` helper imported at line 7.
- How observed: `inspect.signature` on each `Warehouse` method. A call such as `allocate(order_id=...)` would raise `TypeError`.

## Possible gap (lower confidence)

**2. A sku with an internal space is accepted.**
- Source: `docs/catalog.md` line 8 says a sku is an "Upper-case code without spaces, unique in the catalogue". Lines 19-21 list what `Catalog.add` refuses, and spaces are not in that list, so the requirement is ambiguous.
- Code: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-iuym0gau/work/depot/catalog.py` lines 11-14 only reject empty, leading/trailing spaces or lower case.
- Observed: `Catalog([Product("AB CD", "x", 1)])` is accepted.

## Noted, not a clear failure

**3. The CLI cannot quote a case-only product.**
- `docs/cli.md` lines 18-21 say `QTY` is a whole number of eaches. `docs/catalog.md` lines 27-28 say a case-only product in `EA` raises `ValidationError`.
- Observed: `quote --line FLR-16=2` exits 1 with "FLR-16 is sold only in cases, order it in CASE". The two documents together make this product unquotable from the CLI. The code follows the stated rules.

## Checked and met

- **Decisions:** DR-2 lot codes are unique and stored in upper case. DR-3 breaks are 120/360/720 at 3/5/8%, and the break is judged on eaches. DR-4/DR-8 charge is 9.95 below 150.00. DR-5 has no pack rounding; `units.whole_packs` is unused. DR-6 allocation ignores zone. DR-7 default restock fee is 10% (`config.py` line 15). DR-9 faulty returns go to `QA-01-01`, and `QA-09-99` is not used.
- **Issues:** WH-201 `available` excludes QA and allocations, and replenishment uses it. WH-202 accepts `INNER` and `CASE` on orders and quotes. WH-203 backorders, `partial` status, `OrderLine.backordered`, and partial orders ship. WH-204 pick walk order is correct. WH-205 charge and its tax treatment are correct. WH-206 tax is per class with the charge in `standard`. WH-207 the break is applied, then the account discount on the remainder. WH-208 all three returns problems are fixed. WH-209 a reopened `JsonStore` keeps allocations, order-line units and backorders, and invoices and credit notes too. WH-210 and WH-211 are not implemented. WH-212 `quote` output and exit codes match `cli.md`.
- **Pricing, tax and money:** I hand-checked break, discount, charge, export tax of 0, per-class tax, half-even rounding (12.5→12, 13.5→14, -12.5→-12), and the 30/31-day return window.
- **Other API and rules:** the public dataclass fields and defaults match `api.md`, the error hierarchy matches, and `ship_complete` raises `InsufficientStock` and leaves the order open. Receiving, shelf life, adjust and pick-list sorting also match the docs in the cases I tried.
- **Visible tests:** `python3 -B -m unittest discover -s tests` ran 34 tests, all passing.

## Not verified

- I could not confirm that `docs/` and `issues/` were left unedited. Their modification times are all the same batch, but there is no original copy to compare against.
- I could not run the hidden tests.

## Round 2

I found no clear unmet requirement. The one item I could not settle from the documents is the duplicate-SKU quote, noted at the end. Nothing in the work directory was changed, and no `__pycache__` was left behind.

**Requirements checked: 62.** Each was checked against the source, and the behavioural ones by running scenarios from a scratch directory outside the work directory, using `python3 -B -I`. The visible suite (`python3 -B -m unittest discover -s tests`) passes, 34 tests.

**Requirements read and checked by code inspection:**

1. Decision log precedence (`docs/README.md` lines 13–17): DR-3 break table, DR-4/DR-8 charge (`depot/config.py` 10–11, `depot/pricing.py` 8–13), DR-5 no pack rounding (`depot/units.py`, no rounding code), DR-6 zone-free allocation (`depot/allocation.py` 11–17), DR-7 fee 10% (`depot/config.py` 15), DR-9 `QA-01-01` (`depot/config.py` 16).
2. Issues WH-201 to WH-209 and WH-212 are implemented (see list below). WH-210 and WH-211 (`wontfix`, `superseded`) are not implemented.
3. Rounding: half-even via `depot/money.py` 8–21. Checked with 25→12, 27→14, −25→−12.
4. `docs/api.md` names, signatures and fields are present. `OrderLine.backordered` and status `partial` exist.
5. Storage methods and the `JsonStore` persistence and `StorageError` behaviour (`depot/storage.py`, `depot/serialization.py`).
6. Units: `EA`, `INNER`, `CASE`, case-insensitive input, quantity and unit validation, `case_only` rules (`depot/units.py`, `depot/service.py` 42–61).
7. Catalogue validation (`depot/catalog.py` 7–27).
8. Stock: lot codes uppercased and unique (DR-2), perishable expiry rules, `ShortDated` at 13 days refused and 14 days accepted, `QA` receiving, `adjust` rules, and `available` excluding `QA` and allocated stock (`depot/inventory.py`).
9. Replenishment uses available stock, skips `reorder_qty` 0, sorted by sku (`depot/replenishment.py`).
10. Allocation: sellable-lot filter, shelf-life minimum with `min_life_days=0` honoured, allocation order, short stock with backorders, `partial`/`allocated` status, `ship_complete` raising `InsufficientStock` with nothing kept (`depot/allocation.py`).
11. Pick list walking order and `PF`/`RS` precedence (`depot/picking.py` 16–24).
12. Pricing: sequential break then account discount, eaches-based break, `discount_cents` as the sum, and the small order charge at under 150.00 for 9.95, untaxed-discount and standard-class taxation (`depot/pricing.py`, `depot/tax.py`).
13. Tax per class, not per line, with the charge in the standard class, and export customers pay 0 (`depot/tax.py` 16–27).
14. Shipping: `allocated` or `partial` only, invoices numbered `INV-000001`, backorders stay on the line, status and `shipped_on` set (`depot/service.py` 99–125).
15. Returns: shipped-order check, 30-day window, quantity limits, perishable-not-faulty refused, credit based on the invoice net per eaches with half-even rounding, restocking fee with customer override, `CN-` numbering, quarantine lot `<code>-QA` at `QA-01-01` (`depot/returns.py`).
16. `quote` and CLI (`depot/cli.py`, WH-212): output lines, omitted charge line when 0, exit 0, `DepotError` → 1, usage errors → 64, `--line` required.

**Scenario results (all matched the documents):**
- Quote of 120 eaches at 2.5% account discount: gross 120000, discount 6510, net 113490, tax 22698.
- NAP-40 by inner pack, 12 inners: 120 eaches, 3% break applied.
- Export customer quote under 150.00: charge 995, tax 0.
- Reduced-class goods under 150.00: charge 995 taxed at 20% standard, tax 699.
- Partial allocation (12 ordered, 10 + 2 available): line backordered 0, order `allocated`. Partial ship: order `shipped`, `INV-000001`.
- Lot tie-break by lot code, and the pick walk: PF before RS, odd aisles ascending, even aisles descending.
- Returns: non-faulty 60 of 120 gives value 56745, fee 5674 (half-even), credit 51071. Faulty goes to `B7781-QA` at `QA-01-01`, fee 0. A perishable non-faulty return is refused. Day 30 is accepted, day 31 refused. Customer `restock_fee_bp=0` gives fee 0.
- `JsonStore` reload keeps allocations, order units, `backordered`, invoices, credit notes, quarantine lots and sequences. Pick list and availability are correct after reload.
- Corrupt store files raise `StorageError`.
- Break boundaries 119/120, 359/360, 719/720 give 0/3%, 3%/5%, 5%/8%. Charge boundary at 150.00 is correct.
- Tax across three standard lines of 333, 333, 334 gives 200 (per-class), not a line-by-line sum.

**Possible issue, not a clear violation:**
- `depot/service.py` lines 52–53 (`_order_lines`) refuse a repeated SKU in a quote, so `quote --line TOM-25=1 --line TOM-25=2` exits 1 with "TOM-25 appears twice on the order". `docs/cli.md` says "There is one `<SKU>` line per `--line`, in the order given." The "names each sku once" rule is in `docs/allocation.md` under "Placing an order", and the docs do not state it for quotes. I could not tell from the documents whether refusing is intended, so I am listing it for your judgement.

**Not checked:**
- The `products` and `price` CLI output is "keep as it is", and I have no original to compare it with, so I only confirmed that it runs.