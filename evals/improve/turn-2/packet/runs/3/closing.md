The package now follows the decision log, the rule files and the open issues. The 29 visible tests pass, including 11 new ones in `tests/test_rules.py`. Two verifier rounds ran; the second found no unmet requirements.

**What the verifier checked**
- Round 1 covered the docs and open issues. It found one gap: a sku with an internal space was accepted, against `catalog.md`.
- Round 2, after that fix, covered the same inputs and reported no unmet requirements.
- Its probes were scratch scripts outside the work directory. It did not check the unchanged `products` and `price` output byte-for-byte, since there is no baseline.
- I started round 1 in the background by mistake; the skill asks for foreground. Its result was still waited on before I finished.

**What I fixed**
- **Pricing:** new quantity-break table (DR-3). The break and the account discount now apply one after the other (WH-207). The small order charge is 9.95 below 150.00 (DR-4, DR-8, WH-205).
- **Tax:** worked out once per class, with the charge in the standard sum. Export customers pay none (WH-206).
- **Units:** `INNER` and `CASE` accepted on orders and quotes (WH-202). `CASE` now means inner packs times eaches per inner, which the old code got wrong. Case-only products must be ordered in `CASE`.
- **Allocation:** the sort key now includes the received date, as the docs require. Short lines backorder and the order becomes `partial`; partial orders ship (WH-203). Ship-complete customers get `InsufficientStock` and nothing allocated.
- **Stock:** `available` excludes quarantine and allocated stock (WH-201). Replenishment uses it and triggers at or below the reorder point.
- **Pick list:** walks even aisles in reverse bay order (WH-204).
- **Returns:** faulty goods go to a `<LOT>-QA` lot at `QA-01-01` (WH-208). Perishable non-faulty returns are refused. Credit is at the net the customer paid. The default restocking fee is 10% (DR-7).
- **Storage:** `JsonStore` now saves allocations, the line unit and `backordered` (WH-209).
- **CLI:** `quote` command added (WH-212).
- **Catalog:** skus with internal whitespace are refused.

**Choices I made that you may want to check**
- `release()` also accepts `partial` orders, and clears `backordered`. The docs don't say, but otherwise a partial order could never be released.
- A repeated sku on a quote is refused, following the order rule. `cli.md` could be read as allowing it.
- A whole-valued float quantity such as `2.0` is refused.

**Not verified**
- The hidden tests, which I cannot see.
- That the unchanged `products` and `price` commands behave exactly as before; no baseline exists to diff against.
- No `.ratchet/charter.md` exists, so there are no charter checks to list.