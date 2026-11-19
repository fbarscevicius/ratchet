The package now follows the rule files, decision log and open issues, as far as I can verify by reading and running it. Both verifier rounds ran. The second round found no violations. The visible tests pass (8 of 8). I have not run the hidden tests.

**What changed in `depot/`**
- **Pricing (WH-207, DR-3):** the quantity break is taken first, then the account discount on the amount after the break. The break table is the DR-3 one.
- **Small order charge (WH-205, DR-4, DR-8):** 9.95 on goods below 150.00, on quotes and invoices, including export customers. It is never discounted.
- **Tax (WH-206):** worked out once per tax class, with the charge joining the standard class. Export customers pay no tax.
- **Units (WH-202):** `INNER` and `CASE` accepted on orders and quotes. A case is `inner_qty × inners_per_case` eaches; the code previously used only `inners_per_case`. Case-only products refuse `EA`.
- **Short stock (WH-203):** short lines are backordered, the order becomes `partial`, and partial orders can ship. `ship_complete` customers still get `InsufficientStock` with nothing allocated.
- **Allocation order:** ties on expiry break by received date, then lot code.
- **Stock (WH-201):** `available` excludes quarantine and allocated stock. Replenishment uses available stock and lists products at or below the reorder point.
- **Pick list (WH-204):** PF before RS; odd aisles ascending, even aisles descending.
- **Returns (WH-208, DR-7):** faulty goods go to `<lot>-QA` at `QA-01-01`. Non-faulty perishable goods are refused. Credit is based on the price paid. Default restocking fee is 10%.
- **Persistence (WH-209):** `JsonStore` keeps allocations, order-line units and backorders.
- **CLI (WH-212):** `quote --line SKU=QTY` added, with the output and exit codes from `cli.md`.
- **Names and catalogue:** `Warehouse` parameters renamed from `order_id_` to `order_id` to match `api.md`. Skus containing spaces are refused.

**Not implemented, as required:** WH-210 (wontfix) and WH-211 (superseded).

**Choices where the documents are silent**
- `release` also accepts `partial` orders, so backordered orders can be released.
- `release` resets `backordered` to 0.
- A quote with a repeated sku is refused, using the order rule. `cli.md` could be read as allowing repeats; I left it refused.
- `quote` on a case-only product from the CLI fails, because `QTY` is in eaches and case-only goods refuse `EA`.

**Checks the verifier ran**
- Round 1 (60 requirements): found the `order_id_` naming and the space-in-sku gap. I fixed both.
- Round 2 (54 requirements): no confirmed violations. About 90 scenario checks matched hand calculations.
- My own scratch checks covered the quote, credit, quarantine, persistence and pick-order cases.

**Not verified**
- The hidden tests.
- Behaviour unchanged from the original code. There is no git history to diff against.
- Whether the WH-206 result matches the finance sheet. I checked the method and one quote, not a real invoice sheet.
- `depot/reports.py`. No document covers it, so I only read it.
- Boolean prices. `True` passes as an integer price in `catalog.py`.

There is no charter, so no acceptance checks to list. The verification was rubric-style review by an agent, not automated tests, so treat the result as weakly verified until the hidden tests run.