The package now follows the docs and the open issues. The visible suite passes (29 tests: the 8 original plus 21 I added in `tests/test_rules.py`), and I did not edit `docs/` or `issues/`. There was no `.ratchet/charter.md`, so there are no charter checks. Both verifier rounds ran; the second round's only finding was fixed.

**What the verifier checked** (two rounds, about 85 requirements in round 2, from `docs/` and `issues/`)
- Available stock and replenishment (WH-201), units and CASE/INNER conversion (WH-202), short stock, partial status and ship-complete (WH-203), pick-list walking order (WH-204), small order charge and export (WH-205, DR-4, DR-8), per-class tax (WH-206), sequential discounts and the DR-3 break table (WH-207), returns (WH-208, DR-7, DR-9), JsonStore persistence (WH-209), and the `quote` command (WH-212).
- Public names, fields and signatures against `docs/api.md`.

**What I fixed**
- Round 1: CASE lines converted to `inners_per_case` eaches instead of `inner_qty × inners_per_case`, which also corrected the quantity break on those lines.
- Round 1: an unknown lot on a return now raises `ValidationError` instead of `NotFound`, because `returns.md` lists "the lot must have shipped on that order" among the `ValidationError` conditions.
- Round 2: `Warehouse` parameters were named `order_id_`; renamed to `order_id` to match `api.md`.
- Also changed while implementing, from my own reading of the docs:
  - `needs_reorder` now uses `<=` the reorder point, per `stock.md`.
  - Lot allocation order now tie-breaks on received date before lot code.
  - `Catalog.add` refuses a sku with internal spaces, per `catalog.md`.
  - The pick list and the `quote` output follow `allocation.md` and `cli.md`.

**Judgement calls to check**
- `release` now also accepts `partial` orders and clears `backordered`. The docs don't say.
- Case-only products can't be quoted through the CLI, since `--line` takes eaches and `docs/catalog.md` forbids EA on them. That follows the docs, but they don't say what the CLI should do.

**Remains unverified**
- Read but not executed, by me or the verifier: `Catalog.add` refusals, the return value of `adjust`, replenishment ordering, invoice tax on many-line orders, and the DR-5 no-rounding rule.
- No git history, so no diff against the original was produced; I compared against a snapshot I took before editing.