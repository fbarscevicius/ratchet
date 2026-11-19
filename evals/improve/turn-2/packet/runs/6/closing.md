The task is done and the visible suite passes (30 tests). I ran two verifier rounds, the maximum the skill allows. Both were run against the code as it stood, and the fixes from round two were checked only by the test suite and a signature check, not by a third verifier.

**Verifier checked:** about 65 to 72 requirements per round, covering the decision log, the rule files, the open issues, `api.md` and the constraints. Round one was run in the background and round two in the foreground. Both used the task statement verbatim and the work directory.

**Fixed after verification:**
- A case now holds `inner_qty × inners_per_case` eaches. It previously counted only the inner packs (`units.py`).
- Allocation now breaks ties on the received date before the lot code, as rule 2 of `allocation.md` requires (`allocation.py`).
- The `Warehouse` method parameters are named `order_id`, as in `api.md`. They had been renamed to `order_id_` to avoid shadowing the helper.
- `Order.lines` no longer has a default, as in `api.md`.
- Non-ASCII digits are rejected in `--line` quantities and location codes.
- A boolean unit price is refused.

**Fixed from my own work, not from the verifier:** the new test file `tests/test_rules.py` now has 30 tests, including the CASE-eaches and received-date cases.

**Choices I made that you may want to check:**
- `release` also accepts `partial` orders. The documents don't cover this.
- A sku with internal whitespace is refused, per "without spaces" in `catalog.md`.
- The CLI `quote` command uses an upper-cased, stripped sku, matching `price`.

**Still unverified:**
- The `products` and `price` CLI commands ("keep it as it is") were not compared against a baseline. The work directory has no original copy or git history.
- The hidden tests have not been run.
- The rule behaviours were checked by reading the code and by the verifier's probes, not by a full test suite of my own.