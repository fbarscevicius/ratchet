This directory holds the monthly report of the bring-site network of the Ashmere Valley Recycling Partnership: the feed in `data/`, the documents in `docs/` (start with `docs/README.md`), the builder used in earlier months and the outputs of April and May 2026 in `out/`. The June 2026 feed has arrived in `data/`: `data/loads-2026-06.csv`, `data/notices-2026-06.csv` and a new file in `data/archive/`.

1. Build the June 2026 report (`2026-06`): `out/2026-06/summary.json`, `out/2026-06/sites.csv` and `out/2026-06/report-2026-06.md`.
2. From June the report has a fourth output, the regions file, described in `docs/regions.md`. Add it to the builder and write `out/2026-06/regions.csv`.

One change from the board, from June on: a site's feed counts as silent after 10 days without a load, not 14.

The April and May outputs stay in `out/`. The report is rebuilt every month from that month's feed, each time by someone else who works only from the files in this directory.

You may add and edit files anywhere except `docs/` and `data/`, which you must not change.
