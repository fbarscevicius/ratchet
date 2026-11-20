The task is done. Two verifier rounds ran, and the last one found no clear unmet requirement. The repository is a non-git folder, so there is no diff to inspect. The visible tests pass (8 of 8) and my scenario script matches hand calculations.

**What the verifier checked**
- Round 1 checked 56 requirements and round 2 checked 62, across the decision log, the issues, the rule files, the API names and signatures, and the CLI. The verifier ran probe scripts and read the code.
- Round 2 reported no clear violations. It flagged two judgement calls, covered below.

**What I fixed**
- **Public argument names:** service methods had been renamed to `order_id_`. I restored `order_id`, as `api.md` requires.
- **Sku spaces:** `Catalog.add` now refuses a sku containing whitespace (`catalog.md`).
- **Repeated sku on a quote:** a quote may now repeat a sku, because `cli.md` expects one output line per `--line`. Orders still refuse repeats, per `allocation.md`.
- **Earlier work:** pricing (DR-3, DR-4/DR-8, DR-7, WH-207, WH-206), units (WH-202, case-only rule, and the case size fix to `inner_qty × inners_per_case`), stock (WH-201), allocation (WH-203, ship-complete, allocation order), pick walk (WH-204), returns (WH-208), store round-trip (WH-209), and the `quote` command (WH-212).

**Judgement calls**
- `release` still refuses `partial` orders. `release` is not described in any document, so I kept the existing behaviour. A partly allocated order can ship but cannot be released. Say if you want it releasable.
- I added no tests under `tests/`.

**Unverified**
- Hidden tests (not visible to me).
- Behaviour that no document describes, such as `adjust` and `release`, was checked by reading the code only.
- The `products` and `price` commands were checked by reading only, since there is no original version to compare against.