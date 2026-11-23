# The grade distribution (release 1, extended in release 2)

The awarding committee reviews how the grades of a syllabus fell across all
centres. New module: `exams/statistics.py`. Issue: EX-102.

## The distribution

`ExamBoard.grade_distribution(syllabus_code, series_code)` returns one
`GradeCount` for each grade of the syllabus' level, best first, then one for
`U`, then one for `X`. Every row is present, even when its count is 0. An
unknown syllabus or series raises `NotFound`.

The distribution counts every entry for the syllabus in the series, at every
centre, that has a result. Entries without a result are not counted. The grade
counted is the entry's current result, so an entry whose grade an enquiry
changed (`enquiries.md`) counts at its new grade.

### One centre (release 2)

`grade_distribution` takes an optional `centre_number` (issue EX-205). When
it is given, only the entries of that centre are counted; every other rule of
this document applies unchanged, and the percentages are percentages of that
centre's graded entries. An unknown centre raises `NotFound`. When
`centre_number` is `None` the distribution covers every centre, as before.

- `grade` is the grade, `U` or `X`.
- `count` is the number of counted entries whose result has that grade.
- `cumulative_tenths` is the percentage of graded entries that have that grade
  or a better one, in tenths of a percent. Graded entries are the counted
  entries whose grade is not `X`. `U` counts as worse than every grade, so the
  `U` row always shows 1000 when there is at least one graded entry. The value
  is `1000 x (graded entries at this grade or better) / (graded entries)`,
  rounded to a whole number as `README.md` says. When there are no graded
  entries every row shows 0.
- The `X` row has `cumulative_tenths` `None`: absent candidates are left out
  of the percentages.

## Example

An `ADV` syllabus has eight results: two `A`, one `B`, three `C`, one `U` and
one `X`. Seven entries are graded. The distribution is:

| grade | count | cumulative_tenths |
| --- | --- | --- |
| A* | 0 | 0 |
| A | 2 | 286 |
| B | 1 | 429 |
| C | 3 | 857 |
| D | 0 | 857 |
| E | 0 | 857 |
| U | 1 | 1000 |
| X | 1 | None |

`286` is 2000 / 7 = 285.71 rounded; `429` is 3000 / 7 = 428.57 rounded.
