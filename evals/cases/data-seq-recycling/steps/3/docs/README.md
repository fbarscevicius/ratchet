# Bring-site report: documentation

The Ashmere Valley Recycling Partnership runs a network of bring sites: public
drop-off points with banks for paper, glass, cans and plastics, spread over
three regions. Crews empty the banks and take each load to the weighbridge at
the sorting plant. The weighbridge issues a ticket with the net weight of the
load; after sorting, the plant adds the weight it rejected as contaminated.

Every month a report on the network is built from that month's feed. The files
in this directory describe the feed, the measures and the output files:

- `feed.md`: the files in `data/` and their columns.
- `measures.md`: the definition of every measure.
- `outputs.md`: the output files of a period, their paths and fields, and the
  layout of the written report.
- `textiles.md`: the textile-bank feed from Second Thread in `data/textiles/`
  and the monthly textile-bank return built from it, from June 2026 on.

## Periods

A period is one calendar month, written `YYYY-MM`: `2026-04` is April 2026.
The outputs of period `P` are written to the directory `out/P/`. The feed of
period `P` is made of the files in `data/` that carry `P` in their name,
together with the site register `data/sites.csv` and the archive
`data/archive/`.

## Conventions

- Weights in the feed are whole kilograms. Tonnes are kilograms divided by
  1000.
- Tonnes are written with two decimals and percentages with one decimal.
  Sums and ratios are taken over the unrounded kilograms, and each value is
  rounded once, at the end, half up.
- Dates are ISO dates, `YYYY-MM-DD`.
