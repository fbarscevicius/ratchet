# Ashmere Valley bring sites

Monthly report on the bring-site network of the Ashmere Valley Recycling
Partnership.

- `data/`: the feed (site register, weighbridge tickets, notice log, archive).
- `docs/`: what the feed holds, how the measures are defined and what the
  output files contain. Start with `docs/README.md`.
- `out/<period>/`: the outputs of each period.

Build a period with `python3 build.py YYYY-MM`, for example `python3 build.py 2026-04`.

The board reads the figures by rules that are not in `docs/`; they are in `READER-RULES.md` and the builder applies them.
Write the textile-bank return with `python3 textiles.py YYYY-MM` (separate from `build.py`).
