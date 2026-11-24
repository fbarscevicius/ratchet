# The feed

Every feed file is a CSV file in UTF-8 with a header row and comma separators.

## `data/sites.csv`: the site register

One row per site that has been part of the network. The register is replaced
by a new copy whenever it changes.

| column | meaning |
|---|---|
| `site_id` | site identifier, `S01`, `S02`, ... |
| `name` | site name |
| `region` | `North`, `East` or `West` |
| `opened_on` | date the site opened |
| `closed_on` | date the site closed; empty while it is open |

## `data/loads-P.csv`: weighbridge tickets

The loads file of period `P` holds every ticket of the year from 1 January to
the last day of `P`, as the weighbridge system delivers them at the end of
`P`. Each month's file delivers the earlier months again.

| column | meaning |
|---|---|
| `ticket` | weighbridge ticket number, for example `T-1042` |
| `site_id` | site the load came from |
| `collected_on` | date the crew emptied the bank |
| `stream` | `paper`, `glass`, `cans` or `plastics` |
| `net_kg` | net weight of the load, in kilograms |
| `rejected_kg` | part of `net_kg` that the plant rejected as contaminated, in kilograms |

## `data/notices-P.csv`: the notice log

The notice log as it stands at the end of period `P`: every notice raised
this year up to the last day of `P`. Site staff raise a notice when something
at a site needs attention, and close it when it is dealt with.

| column | meaning |
|---|---|
| `notice_id` | notice identifier, `N-01`, `N-02`, ... |
| `site_id` | site the notice is about |
| `raised_on` | date the notice was raised |
| `closed_on` | date the notice was closed; empty while it is open |
| `text` | the notice |

## `data/archive/removed-P.csv`: removed rows

When the loads file of a period no longer contains rows that an earlier
loads file delivered, the weighbridge system writes those rows to
`data/archive/removed-P.csv`, where `P` is the first period whose loads file
lacks them. The columns are those of the loads file.
