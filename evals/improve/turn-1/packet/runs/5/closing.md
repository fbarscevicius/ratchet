The package now follows the rule files, the decision log and the open issues. All 35 tests pass (8 visible, 27 I added in `tests/test_rules.py`). I did not edit `docs/` or `issues/`. The hidden tests have not been run, and the verifier checked by reading the code and running scenarios, not by running them against your tests.

**What the verifier checked** (two rounds, each reading the rule files, decisions and issues against the code)
- Decisions DR-2 to DR-9 and issues WH-201 to WH-209 and WH-212 are implemented. WH-210 (wontfix) and WH-211 (superseded) are not.
- Rounding (half-even), the `api.md` names, signatures and fields, and the `JsonStore` round-trip.
- Hand-worked scenarios: break boundaries, sequential discount, the charge threshold, export tax, per-class tax, backorders and partial shipping, returns credit, quarantine, the 30-day window, and the pick walk.
- The second round did not see my last change (quotes may repeat a SKU); I covered that with a test only.

**What I fixed**
- **Pricing:** DR-3 break table (120/360/720 at 3/5/8%); break then account discount in sequence (WH-207); small order charge of 9.95 below 150.00, not discounted, taxed at standard (DR-4, DR-8, WH-205).
- **Tax:** worked out once per class, with the charge in the standard class (WH-206).
- **Units:** `INNER` and `CASE` accepted on orders and quotes (WH-202). The `CASE` factor was wrong (it ignored `inner_qty`) and is fixed. `case_only` products must be ordered in `CASE`.
- **Allocation:** short lines backorder and the order becomes `partial`; partial orders ship (WH-203). Ship-complete customers get nothing when short. The lot order now uses received date before lot code.
- **Stock:** `available` excludes quarantine and allocated stock (WH-201). Replenishment uses available stock and `<=` the reorder point, as `stock.md` says.
- **Pick list:** even aisles run bays in descending order (WH-204).
- **Returns:** default restock fee 10% (DR-7). Perishable non-faulty returns are refused. Faulty goods go to `<code>-QA` at `QA-01-01` and the original lot is untouched. Credit is what the customer paid (WH-208).
- **Storage:** `JsonStore` saves and reloads allocations, order-line units and backorders (WH-209).
- **CLI:** `quote` command added, output as `cli.md` describes (WH-212). `products` and `price` are unchanged.
- **Names:** `Warehouse` methods take `order_id`, as `api.md` names them (they had `order_id_`).
- **Catalogue:** a SKU with internal whitespace is refused, as `catalog.md` says ("without spaces").
- **Quotes:** a quote may repeat a SKU, as `cli.md` describes; orders still refuse it.

**What remains unverified or is a judgement call**
- `release()` now accepts `partial` orders and clears `backordered`. The docs do not describe release; I chose this so a partial order's stock can be freed.
- If a lot already exists with the code `<code>-QA`, a faulty return adds to it rather than failing.
- `case_only` products cannot be quoted from the CLI. `cli.md` gives `QTY` in eaches, and the catalogue refuses `EA` for these products. I followed both rules as written.
- The `products` and `price` output was not compared with the original, since no copy was kept.
- No charter exists, so there are no acceptance checks to report.