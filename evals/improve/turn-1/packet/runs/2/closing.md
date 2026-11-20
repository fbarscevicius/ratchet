The package now follows `docs/` and the open issues (WH-201 to WH-209 and WH-212). The 30 tests pass: the 8 original ones plus 22 new ones in `tests/test_rules.py`. WH-210 and WH-211 are not implemented, as their status requires. There was no `.ratchet/charter.md`, so no charter checks apply.

**What the verifier checked** (two rounds, run on the same task statement)
- Every rule in `docs/` and every open or closed issue, checked against the source, with hand-computed scenarios.
- The public names and signatures in `docs/api.md`, and the constraints (integer cents, eaches, injected clock, standard library only).
- Round 1 covered 156 items and round 2 covered 143, with heavy overlap.

**What I fixed**
- Case size (round 1): a case is now `inner_qty` × `inners_per_case` eaches, as `docs/units.md` says. The code had used `inners_per_case` alone.
- Argument names (round 2): `Warehouse` methods now take `order_id`, as `docs/api.md` specifies. The original code had `order_id_`, so this was an existing violation.
- Pricing: new quantity break table (DR-3), break then account discount applied in turn (WH-207), small order charge of 9.95 below 150.00 (DR-4 as amended by DR-8), with export tax at 0.
- Tax: worked out once per class, with the charge in the standard class (WH-206, WH-205).
- Stock and replenishment: `available` excludes quarantine and allocated stock, and reorder uses it at or below the reorder point (WH-201). Allocation uses the full tie-break order.
- Orders: INNER and CASE units on orders and quotes, with case-only products requiring CASE (WH-202). Short lines are backordered and the order becomes `partial`, which can ship. Ship-complete customers still get nothing (WH-203). `OrderLine.backordered` is added.
- Pick walk: odd aisles up, even aisles down (WH-204).
- Returns: faulty goods go to `<lot>-QA` at `QA-01-01`. Perishable goods that are not faulty are refused. Credit is at the price paid, and the default restocking fee is 10% (WH-208, DR-7).
- Persistence: `JsonStore` saves and reloads allocations, order-line units and `backordered` (WH-209).
- CLI: `quote --line SKU=QTY` added (WH-212).

**Judgement calls you may want to check**
- `release` now also accepts `partial` orders; the documents don't cover release.
- A sku with internal whitespace is now refused, following "without spaces" in `catalog.md`.
- `quote` on the CLI upper-cases the sku, as `price` already does.
- A third tuple item of `None` still raises `ValidationError`. The docs could be read either way.
- Rejected orders still consume an order number, as before. No document covers this, so I left it.

**What remains unverified**
- Behaviour no document describes is unchanged: there is no git history or baseline to diff against.
- `docs/` and `issues/` are unedited, but this could not be checked independently for the same reason.
- The hidden tests were not available, so they are not checked.
- Some paths were checked only by reading: a 0-day minimum shelf life with a 0% restocking fee, and exact-half-cent discounts.