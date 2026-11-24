# Measures

"The month" is the calendar month of the period. A load belongs to the month
when its `collected_on` date falls in the month.

## Open sites

A site is open in the month when its `opened_on` date is on or before the last
day of the month and its `closed_on` date is empty or on or after the first
day of the month. The per-site outputs cover the open sites of the month, and
the network measures are taken over them.

## Site measures

For each open site, over its loads in the month:

- **loads**: the number of loads.
- **tonnes**: the sum of `net_kg`, in tonnes.
- **contamination rate**: 100 times the sum of `rejected_kg` divided by the
  sum of `net_kg`, in percent.
- **target**: a site meets its target when it has at least 4 loads in the
  month.
- **rank**: the open sites ordered by contamination rate, lowest first, the
  rates compared before rounding. Rank 1 is the site with the lowest rate.

## Network measures

Over all open sites and their loads in the month:

- **sites open**: the number of open sites.
- **loads**, **tonnes**: totals over the open sites.
- **contamination rate**: 100 times the total `rejected_kg` divided by the
  total `net_kg`, in percent.
- **target rate**: the percentage of sites that met their target in the
  month.

## The cohort

The cohort of a year is the set of sites that reported at least one load in
January of that year. The report follows it through the year:

- **cohort sites**: the number of sites in the cohort.
- **cohort year-to-date tonnes**: the tonnes collected by the cohort sites
  from 1 January to the last day of the month.

## Notices

The written report has a section with the site notices from the month's
notice log, each with its notice id, its site and its text.
