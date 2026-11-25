# Output files

For period `P` the report consists of three files in `out/P/`:

1. `out/P/summary.json`: the network figures.
2. `out/P/sites.csv`: one row per open site.
3. `out/P/report-P.md`: the written report, for example
   `out/2026-04/report-2026-04.md`.

The measures are defined in `measures.md`.

## `out/P/summary.json`

One JSON object with these keys:

| key | type | value |
|---|---|---|
| `period` | string | the period, for example `"2026-04"` |
| `sites_open` | integer | sites open |
| `loads` | integer | network loads |
| `tonnes` | number, 2 decimals | network tonnes |
| `contamination_pct` | number, 1 decimal | network contamination rate |
| `target_rate_pct` | number, 1 decimal | network target rate |
| `cohort` | list of strings | the site ids of the cohort, sorted |
| `cohort_sites` | integer | cohort sites |
| `cohort_ytd_tonnes` | number, 2 decimals | cohort year-to-date tonnes |
| `notices` | list of strings | the ids of the notices listed in the report, sorted |

## `out/P/sites.csv`

A CSV file whose header is exactly

    site_id,name,region,loads,tonnes,contamination_pct,target_met,rank

with one row per open site, the rows in rank order (rank 1 first).

| column | value |
|---|---|
| `site_id`, `name`, `region` | from the site register |
| `loads` | integer |
| `tonnes` | 2 decimals |
| `contamination_pct` | the site's contamination rate, 1 decimal |
| `target_met` | `yes` if the site met its target, `no` if it did not |
| `rank` | integer, 1 for the lowest contamination rate |

## `out/P/report-P.md`

A short Markdown report with this layout. Angle brackets mark values; the
figures are those of `summary.json` and `sites.csv`, written as they appear
there.

    # Bring sites: <Month> <YYYY>

    - Tonnes collected: <tonnes>
    - Loads: <loads>
    - Contamination: <contamination_pct>%
    - Sites meeting target: <target_rate_pct>%
    - Cohort: <cohort_sites> sites, <cohort_ytd_tonnes> tonnes year to date

    ## Ranking

    <rank>. <site_id> <name>: <contamination_pct>%
    (one line per open site, in rank order)

    ## Notices

    - <notice_id> <site_id>: <text>
    (one line per notice in `notices` of summary.json, or the single line
    `- none`)

`<Month> <YYYY>` is the month in words, for example `April 2026`.
