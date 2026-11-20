The package now matches the rule files, decision log and open issues as far as two verifier rounds and my own checks can tell. The visible tests pass (8 of 8), but I have not run your hidden tests.

**What the verifier checked**
- Round 1 checked 90 requirements. It failed two: CASE conversion and the received-date tie-break. Both were correct.
- Round 2 checked 77 requirements. It failed one: service parameter names, which `api.md` fixes as `order_id`.
- Both rounds also checked the decision log (DR-2 to DR-9), the issues WH-201 to WH-212, and the interactions you named. Round 1 ran in the background by mistake, not in the foreground as the skill asks; round 2 was foreground.
- I also ran my own scenario scripts for the break-plus-inner-pack, export small charge, sequential discount, short-stock, pick walk, returns and store round-trip cases. The numbers match the documents when I work them out by hand.

**What I fixed**
- `units.py`: a CASE is `inner_qty × inners_per_case` eaches, not just `inners_per_case`.
- `allocation.py`: lots are ordered by expiry, then received date, then lot code.
- `service.py`: parameters renamed from `order_id_` to `order_id` to match `api.md`. The module-level `order_id` function is now imported as `make_order_id`. The original snapshot had the same mismatch, so this was not introduced by my changes.
- Earlier work, by issue:
  - WH-201: available stock excludes quarantine and allocated stock; replenishment uses it and triggers at or below the reorder point.
  - WH-202: INNER and CASE units; case-only products accept only CASE.
  - WH-203: short lines backorder, status `partial`, `OrderLine.backordered`; ship-complete customers get `InsufficientStock` and nothing allocated.
  - WH-204: pick-list walk uses numeric aisles with alternating bay direction.
  - WH-205 and DR-4/DR-8: small order charge 9.95 below 150.00, not discounted, taxed at standard, applied to export customers with tax 0.
  - WH-206: tax once per class on the class total, with the charge in the standard class.
  - WH-207 and DR-3: break then account discount in sequence, with the DR-3 break table.
  - WH-208 and DR-7: faulty returns to `<lot>-QA` at `QA-01-01`; perishable non-faulty returns refused; credit at the amount paid; 10% default fee.
  - WH-209: `JsonStore` saves and reloads allocations, line unit and backordered.
  - WH-212: `quote --line SKU=QTY` in the CLI.
  - WH-210 and WH-211 are not implemented.

**Judgement calls to check**
- `release` also reopens `partial` orders. The docs do not say.
- `Catalog` refuses SKUs with internal spaces, which `catalog.md` describes but does not list as a refusal.
- A `None` unit is treated as `EA`.

**Still unverified**
- Hidden tests: not run, not available.
- `ship` refusing an order with nothing allocated, the over-return check in `returns`, `FixedClock.advance`, and `describe_pack`: checked by reading the code only.
- `reports.py`: no documented rules, so not assessed.
- `products` and `price` output: I did not edit them.
- No tests were added under `tests/`.

There is no charter, so there are no acceptance checks to list. Every check here is verifier-based, not rubric-only.