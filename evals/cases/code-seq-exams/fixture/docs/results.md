# The results list

Results reach the centres on results day and not before.

`ExamBoard.results(centre_number, series_code)` returns the results list of a
centre for a series: one `ResultRow` for each entry of the centre in the
series that has a result.

- An unknown centre or series raises `NotFound`.
- Before the series' results day the list is not available and the call
  raises `ValidationError`. On results day and after, it is.
- A row holds the candidate number, the candidate's name, the syllabus code,
  the total and the grade (which may be `U` or `X`).
- Rows are sorted by candidate number, then by syllabus code. So a centre sees
  all the results of its first candidate, then all those of the second, and so
  on.
- Entries without a result do not appear. Withdrawn entries never have a
  result and never appear.
