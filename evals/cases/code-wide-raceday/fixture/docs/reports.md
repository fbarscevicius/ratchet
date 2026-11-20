# Race report

`category_winners(store, race_id)` gives a dict from category code to the list
of runner ids with category position 1 on the result list (`results.md`), in
the order of the list. Keys are in code order. A category with no finisher has
no key.

`race_report(store, race_id)` gives a short plain-text report for the league
newsletter:

```
Tarn 10K, 2026-05-17, 10000 m
Entries: 12 (withdrawn 1)
Finishers: 9, DNF: 1, DQ: 1
Winners:
  MSEN Bob Hale 0:41:10
  WSEN Ann Lee 0:39:30
```

`Entries` counts every entry of the race, withdrawn ones included. The
`Winners` lines follow `category_winners`, with each winner's result time; the
`Winners:` line is left out when there are no finishers. Every line ends with
`\n`.
