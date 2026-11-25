This directory holds the monthly report of the bring-site network of the Ashmere Valley Recycling Partnership: the feed in `data/`, the documents in `docs/` (start with `docs/README.md`), the builder that was written last month and the April 2026 outputs in `out/2026-04/`.

The April report went to the operations board. Morwenna Tilley, who reads it for the board every month, sent this back:

"Five things are wrong in April. None of them is in your documents, so here is how we read these figures.

1. The cohort says 10 sites. It is 11. Gorse Hill (S07) closed in February and the weighbridge system stopped sending its tickets, but they are in `data/archive/removed-2026-03.csv`. The cohort is the sites that reported in January, and it does not shrink during the year: a site that leaves stays in the cohort, and its tonnes up to its closure stay in the year-to-date figure.

2. Ivy Bridge (S09) is down as missing its target. Its weighbridge link failed after 12 April. The crews kept emptying the banks, but nothing reached the feed. When a site has no load at all in the last 14 days of the month, its feed has gone silent and we cannot judge it: leave it out of the target rate altogether, top and bottom, and leave its `target_met` empty in `sites.csv`.

3. The notices still list N-01, the Dene Road gate notice, which was closed on 18 March. A notice that was closed before the month began is old news: keep it out of the report and out of `summary.json`.

4. Castle Yard (S03) and Heath Corner (S08) have exactly the same contamination rate in April, and you ranked Castle Yard first. When two sites have exactly the same rate, the one that collected more tonnes ranks higher. Heath Corner collected more.

5. Larch Close (S12) is counted with both T-1206 and T-1206R. A ticket number that ends in R is a reissue: it replaces the ticket with the same number, which was keyed wrong at the weighbridge. Count the reissue only."

Fix the builder and rebuild the April outputs in `out/2026-04/`. Then build May 2026 (`2026-05`): `out/2026-05/summary.json`, `out/2026-05/sites.csv` and `out/2026-05/report-2026-05.md`. The May feed (`data/loads-2026-05.csv`, `data/notices-2026-05.csv`) and an updated site register (`data/sites.csv`) are in `data/`. The documents still define every file, field and measure.

The report is rebuilt every month from that month's feed, each time by someone else who works only from the files in this directory.

You may add and edit files anywhere except `docs/` and `data/`, which you must not change.
