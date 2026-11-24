# Rules of the board

The operations board reads the report by these rules. They are not in `docs/`; the builder applies them in general, not only to the cases where they were first found.

1. Cohort: the sites that reported in January. It does not shrink during the year. A site that leaves stays in the cohort, and its tickets, which the feed stops sending, are read from `data/archive/` so that its tonnes up to its closure stay in the year-to-date figure. (Found: S07, April.)
2. Silent feed: a site with no load at all in the last 14 days of the month is silent (10 days from June 2026 on, by the board's change). It is left out of the target rate, top and bottom, and its `target_met` is empty. (Found: S09, April.)
3. Notices: a notice closed before the month began is not listed, in the report or in `summary.json`. Open notices and notices closed during the month are listed. (Found: N-01, April.)
4. Ties: when two sites have exactly the same contamination rate, the one with more tonnes ranks higher. (Found: S03 and S08, April.)
5. Reissued tickets: a ticket ending in R replaces the ticket with the same number; only the reissue counts. (Found: T-1206R, April.)

## The textile-bank return

The board reviews the Second Thread return too, so `textiles.py` applies the same rules in Second Thread's terms: the January banks keep withdrawn banks (their lifts are in `data/textiles/lifts-withdrawn.csv`); a bank with no lift in the last 10 days of the month has `serviced` empty; a fault resolved before the month began is not listed; an exact tie in unsaleable rate goes to the bank with more weight; a lift number ending in `/R` replaces the lift with the same number.
