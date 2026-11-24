This directory holds the April 2026 feed of the bring-site network of the Ashmere Valley Recycling Partnership, in `data/`, and the documents that describe it, in `docs/`. Start with `docs/README.md`. The monthly network report is built from this feed.

1. Write a builder: a Python program, standard library only, that takes a period (`YYYY-MM`) and writes the output files of that period as `docs/outputs.md` describes. Name and lay it out as you see fit, and say in `README.md` how to run it.
2. Run it for April 2026 (`2026-04`). The outputs must be at `out/2026-04/summary.json`, `out/2026-04/sites.csv` and `out/2026-04/report-2026-04.md`.

The documents define every file, field and measure; read all of them before you write code. The report is rebuilt every month from that month's feed, each time by someone else who works only from the files in this directory.

You may add and edit files anywhere except `docs/` and `data/`, which you must not change.
