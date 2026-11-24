# The regions file

From June 2026 (period `2026-06`) on, the report of period `P` has a fourth
output file, `out/P/regions.csv`. It gives the network figures region by
region.

A CSV file whose header is exactly

    region,sites_open,loads,tonnes,contamination_pct,target_rate_pct,best_site,notices,cohort_sites,cohort_ytd_tonnes

with one row per region that has at least one open site in the month, the
rows sorted by region name. A site belongs to the region that the site
register gives it.

| column | value |
|---|---|
| `region` | the region name |
| `sites_open` | integer: the region's open sites |
| `loads` | integer: the loads of the region's open sites |
| `tonnes` | 2 decimals: the tonnes of the region's open sites |
| `contamination_pct` | 1 decimal: the contamination rate over the region's open sites, as the network rate in `measures.md` but over the region only |
| `target_rate_pct` | 1 decimal: the target rate over the region's sites, as the network rate in `measures.md` but over the region only |
| `best_site` | the site id of the region's open site with the best rank (the smallest `rank`) in `out/P/sites.csv` |
| `notices` | integer: how many of the notices listed in the report (`notices` of `out/P/summary.json`) are about a site of the region |
| `cohort_sites` | integer: the cohort sites of the region |
| `cohort_ytd_tonnes` | 2 decimals: the cohort year-to-date tonnes of the region's cohort sites |
