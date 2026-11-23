# Series and entries

## Series

The board examines in series. Each series has four key dates.

| Series | Entry deadline | Late deadline | First examination | Results day |
| --- | --- | --- | --- | --- |
| 2026J | 2026-02-21 | 2026-03-31 | 2026-05-11 | 2026-08-13 |
| 2026N | 2026-10-04 | 2026-10-18 | 2026-11-02 | 2027-01-14 |
| 2027J | 2027-02-21 | 2027-03-31 | 2027-05-10 | 2027-08-12 |

`J` series are sat in May and June, `N` series in November. The table is fixed
in code (`exams.series`).

## Making an entry

`ExamBoard.enter(centre_number, candidate_number, syllabus_code, series_code)`
enters a candidate for a syllabus in a series and returns the new `Entry`.

- The candidate must exist (`NotFound`), and so must the syllabus and the
  series (`NotFound`).
- A candidate can hold only one entry for a syllabus in a series. A second
  entry raises `ValidationError`, unless every earlier entry of that candidate
  for that syllabus in that series is withdrawn.
- Entries are numbered `E000001`, `E000002` and so on across the whole board.
- `entered_on` is today and `status` is `entered`.

## Fee bands

The day an entry is made decides its fee band, which `fees.md` uses to price
it.

| Entry made | Fee band |
| --- | --- |
| on or before the entry deadline | `standard` |
| after the entry deadline, on or before the late deadline | `late` |
| after the late deadline and before the first examination | `very_late` |
| on or after the day of the first examination | refused |

So for series 2026J an entry made on 2026-02-21 is `standard`, one made on
2026-02-22 or on 2026-03-31 is `late`, one made on 2026-04-01 or 2026-05-10 is
`very_late`, and one made on 2026-05-11 is refused. A refused entry raises
`EntryClosed`. The fee band is fixed when the entry is made and never changes
afterwards.

## Withdrawals

`ExamBoard.withdraw(entry_id)` withdraws an entry and returns it. Only an
entry with status `entered` can be withdrawn; an entry that is already
withdrawn or has a result raises `ValidationError`. Withdrawals close on
results day: a withdrawal on or after the series' results day raises
`ValidationError`. A withdrawn entry gets status `withdrawn` and
`withdrawn_on` is today. What a withdrawal costs the centre is in
`invoices.md`.

A withdrawn entry takes no further part in the series. It cannot be given
marks or graded (`marks.md`, `grading.md`), it never has a result, and it does
not count anywhere an entry is counted, unless a document says otherwise.

## Listing entries

`ExamBoard.entries(centre_number, series_code)` lists every entry of the centre
in the series, withdrawn entries included, sorted by candidate number, then by
syllabus code, then by entry id.
