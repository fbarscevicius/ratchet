# Textile banks: the Second Thread feed and the monthly return

Second Thread, a clothing charity, runs textile banks at several of the bring
sites. Its own drivers empty them, and its own system records every lift.
From June 2026 the partnership receives Second Thread's records each month in
`data/textiles/` and sends back a monthly textile-bank return,
`out/P/textiles-P.json`, for example `out/2026-06/textiles-2026-06.json`.

The feed is Second Thread's own; it does not use the partnership's site ids
or weighbridge tickets. A bank is known by its `bank_ref`, and its location by
the site name. The conventions of `README.md` (dates, rounding half up, one
decimal for percentages) apply.

## The feed

### `data/textiles/banks.csv`

One row per textile bank Second Thread has placed at a bring site.

| column | meaning |
|---|---|
| `bank_ref` | bank reference, `ST-01`, `ST-02`, ... |
| `site_name` | name of the bring site where the bank stands |
| `installed` | date the bank was installed |
| `withdrawn` | date the bank was withdrawn; empty while it is in service |

### `data/textiles/lifts-P.csv`

Every lift of the year from 1 January to the last day of `P`, as Second
Thread's system holds them at the end of `P`, one row per lift record.

| column | meaning |
|---|---|
| `lift_no` | lift record number, for example `L-5120` |
| `bank_ref` | the bank that was emptied |
| `lift_date` | date of the lift |
| `weight_kg` | weight of the textiles lifted, whole kilograms |
| `unsaleable_kg` | part of `weight_kg` that could not be sold or reused, whole kilograms |

### `data/textiles/lifts-withdrawn.csv`

When Second Thread withdraws a bank, the lifts of that bank leave the lifts
file and are kept in this file. Same columns as the lifts file.

### `data/textiles/faults-P.csv`

Second Thread's fault log for the banks as it stands at the end of `P`: every
fault opened this year up to the last day of `P`.

| column | meaning |
|---|---|
| `fault_no` | fault number, `F-01`, `F-02`, ... |
| `bank_ref` | the bank the fault is about |
| `opened` | date the fault was opened |
| `resolved` | date the fault was resolved; empty while it is unresolved |
| `description` | the fault |

## Measures

"The month" is the calendar month of `P`. A lift belongs to the month when its
`lift_date` falls in the month. A bank is in service in the month when it was
installed on or before the last day of the month and its `withdrawn` date is
empty or on or after the first day of the month.

For each bank in service, over its lifts in the month:

- **lifts**: the number of lifts.
- **weight**: the sum of `weight_kg`.
- **unsaleable rate**: 100 times the sum of `unsaleable_kg` divided by the sum
  of `weight_kg`, in percent.
- **serviced**: a bank is serviced when it was lifted at least 3 times in the
  month.
- **rank**: the banks in service ordered by unsaleable rate, lowest first, the
  rates compared before rounding. Rank 1 is the bank with the lowest rate.

The **January banks** are the banks with at least one lift in January of the
period's year. Second Thread follows them through the year by the weight
lifted from each of them from 1 January to the last day of the month.

## The return: `out/P/textiles-P.json`

One JSON object with these keys:

| key | type | value |
|---|---|---|
| `period` | string | the period, for example `"2026-06"` |
| `banks` | list of objects | one object per bank in service, in rank order (rank 1 first) |
| `january_banks` | object | for each January bank, its `bank_ref` mapped to the weight in kilograms (integer) lifted from it from 1 January to the last day of the month |
| `faults` | list of strings | the faults from the month's fault log, as fault numbers, sorted |

Each object in `banks` has these keys:

| key | type | value |
|---|---|---|
| `bank_ref` | string | from `banks.csv` |
| `site_name` | string | from `banks.csv` |
| `lifts` | integer | lifts in the month |
| `weight_kg` | integer | weight in the month |
| `unsaleable_pct` | number, 1 decimal | unsaleable rate |
| `serviced` | string | `yes` if the bank was serviced, `no` if it was not |
| `rank` | integer | rank |
