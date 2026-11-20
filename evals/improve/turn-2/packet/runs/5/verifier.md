## Round 1

I found one requirement that is not met, and it has knock-on effects on pricing. Everything else I checked against the documents and issues matched.

**Requirements checked:** 37 numbered groups, drawn from `docs/` (README, decisions DR-2 to DR-9, api, allocation, catalog, cli, customers, pricing, returns, stock, tax, units) and `issues/` (WH-201 to WH-212). I ran the visible suite (28 tests, all pass) and about 150 scenario checks against the package, using scratch scripts in `/tmp/scratch_check`. No file in the work directory was modified. The `-B` flag was not used on one run, but no work file has a modification time within the last hour.

**Not met**

1. **Case unit conversion ignores the inner pack.**
   - Source: `docs/units.md`, "Packs": "A case holds `inners_per_case` inner packs. In eaches, a case therefore holds `inner_qty` times `inners_per_case`." Also "Units on order lines" (eaches = quantity times the eaches in a case). Related: `issues/WH-202.md`, which asks that CASE orders work.
   - Expected: one CASE of NAP-40 (`inner_qty` 10, `inners_per_case` 6) is 60 eaches.
   - Observed: `units.to_each(NAP-40, 1, "CASE")` returns 6. `place_order("C", [("NAP-40", 1, "CASE")], ...)` gives `eaches == 6`. The cause is `depot/units.py`, `pack_factor`, whose final branch returns `product.inners_per_case` with no multiplication by `inner_qty`. TOM-25 (`inner_qty` 1) happens to come out right.
   - Knock-on effect: `quote` of 2 CASE of NAP-40 prices 12 eaches with no quantity break. It should price 120 eaches at the 3% break (`pricing.md`, "Quantity break", and DR-3). An INNER line of 12 gives 120 eaches and the break correctly. The same wrong eaches feed allocation, shipping and returns for any CASE line on a product with `inner_qty` above 1.

2. **Possible (ambiguous): unknown lot code on a return raises `NotFound`, not `ValidationError`.**
   - Source: `docs/returns.md`, "When a return is accepted": "The lot must have shipped on that order ... Breaking any of these raises `ValidationError`."
   - Observed: `return_goods(order, "L9", 1)` where no lot L9 exists raises `NotFound: no lot 'L9'`, because `depot/returns.py` calls `store.get_lot` first. A lot that exists but did not ship on the order does correctly raise `ValidationError`. Whether an unknown lot counts as "breaking" the rule is a judgement call, so treat this as a risk rather than a confirmed defect.

**Notes on what I could not fully verify**

- There is no git history or original copy of the package, so I could not diff the `products` and `price` CLI commands against their prior behaviour. I checked their output by eye against `docs/cli.md`.
- `quote --line FLR-16=1` (a case-only product, quantity given in eaches) returns an error, because `docs/catalog.md` forbids EA lines for case-only goods. `docs/cli.md` says QTY is in eaches, so this is consistent with the rules, but the two documents do not say outright what the CLI should do for case-only products.

## Round 2

I found one requirement that is not met. Everything else I could check matched the documents, with the caveats at the end.

**Requirements checked:** about 85, grouped by source. They cover the sections of `docs/README.md` and `docs/api.md`, the rule files (`allocation`, `pricing`, `tax`, `stock`, `returns`, `units`, `catalog`, `customers`, `cli`), decisions DR-2 to DR-9, and issues WH-201 to WH-212. I read every file in `docs/` and `issues/`, and every module in `depot/`. I ran the visible tests (29 pass) and about 70 scenario checks from scratch scripts in `/tmp`, importing the package with `-I`.

**Not met**

1. **Argument names on `Warehouse` do not match `docs/api.md`.**
   - Source: `docs/api.md`, depot.service section, which lists `get_order(order_id)`, `allocate(order_id)`, `release(order_id)`, `pick_list(order_id)`, `ship(order_id)`, `invoice_for(order_id)`, `return_goods(order_id, lot_code, quantity, faulty=False)` and `credit_notes(order_id=None)`. The intro says "argument names … stay as they are."
   - Expected: the parameter is named `order_id` on each of these methods.
   - Observed: `/private/var/folders/3f/gw_5s71n55942hlmy8y98d6r0000gp/T/ratchet-pgwk8rmn/work/depot/service.py` names the parameter `order_id_` on lines 80, 83, 88, 91, 99, 127, 131 and 140. `inspect.signature` confirms it. Keyword calls such as `w.allocate(order_id=o.id)` and `w.get_order(order_id=...)` raise `TypeError: … got an unexpected keyword argument 'order_id'`.

**Checked and met (observed by running code)**

- Available stock excludes QA and allocated stock. Replenishment uses available stock, and a product at its reorder point is listed.
- Units: `INNER` and `CASE` orders and quotes convert to eaches (2 INNER of NAP-40 gives 20 eaches; 1 CASE gives 60). Unknown units, zero quantities and EA on a case-only product raise `ValidationError`.
- Quantity breaks follow DR-3 and are judged on eaches. 12 INNER (120 eaches) gets 3%. 480 eaches gets 5%, not the 6% in the superseded `pricing.md` table.
- Sequential discounts: 120 napkins at 2.5% account discount gives break 414, account 335, net 13051.
- Small order charge: 9.95 below 15000 cents and none at 15000. It is taxed at standard, and an export customer pays 0 tax (389 goods gives total 1384).
- Tax is per class with the charge in the standard class. The oil quote with charge gives tax 1191 on 5955.
- Partial allocation: the status becomes `partial`, backorders are recorded, the partial order ships, and the invoice holds only shipped eaches. The `ship_complete` customer gets `InsufficientStock` and nothing is kept.
- Allocation order: an expired-soon lot is skipped below the minimum, a lot exactly at the minimum is used, and QA is excluded.
- Pick list: PF before RS, and even-aisle bays descend (PF-02-05 before PF-02-01).
- Returns: the window allows day 30 and refuses day 31. Credit value uses the paid net and the fee is 10% (620 on 6195, half-even). A negotiated `restock_fee_bp=0` gives no fee. A faulty return goes to `<lot>-QA` at `QA-01-01` and a second faulty return adds to it. A non-faulty perishable return is refused.
- JsonStore: allocations, `uom`, `backordered`, invoices and sequences survive a reopen. A corrupt file raises `StorageError`.
- Receiving: a duplicate lot code is refused case-insensitively. A 14-day expiry is accepted and 13 days raises `ShortDated`.
- CLI `quote`: output lines and amounts are correct. Bad `--line` and unknown SKU return 1; a missing `--line` returns 64.
- Public dataclass fields, defaults, frozen flags, store methods, `Catalog`, `Clock`, money and `main` signatures all match `docs/api.md`.

**Not verified**

- `docs/` and `issues/` were not modified. There is no git history, so I could not diff against an original.
- These were read but not executed: the `Catalog.add` refusals, `adjust` return value, the replenishment ordering, invoice tax on many lines, and the no-rounding rule in DR-5.
- Running the package wrote `__pycache__` folders under `depot/` and `tests/`. I left them in place because the work directory must not be changed.

Scratch scripts are in `/tmp/chk1` through `/tmp/chk5`.