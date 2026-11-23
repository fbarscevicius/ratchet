# Enquiries about results (release 2)

After results day a centre that doubts a result can ask the board to check
it. The board offers four services. New module: `exams/enquiries.py`.
Issue: EX-201.

## Services

| Service | Name | Window after results day | Components covered | Levels |
| --- | --- | --- | --- | --- |
| `ER1` | Clerical re-check | 30 days | every component the candidate sat | both |
| `ER2` | Review of marking | 30 days | the written or practical components asked for | both |
| `ER2P` | Priority review of marking | 10 days | the written or practical components asked for | `ADV` only |
| `ER3` | Copy of marked script | 30 days | the written components asked for | both |

A clerical re-check makes sure every page was marked and the marks were added
up and entered correctly. A review of marking has a senior examiner mark the
components again. The priority review is the same as a review, done faster,
for candidates whose university place depends on the result. A copy of a
marked script sends the centre a copy of the candidate's marked paper; the
mark is not looked at again.

The fees are in `fees.md`.

## Requesting a service

`ExamBoard.request_review(entry_id, service, component_codes=())` records an
enquiry and returns it. An unknown entry raises `NotFound`. Every other
problem raises `ValidationError`:

1. The service must be one of the four codes above.
2. The entry must have a result, and the grade of that result must not be
   `X`: a candidate who sat nothing has no script to check.
3. Today must be from the series' results day to the last day of the
   service's window, which is results day plus the number of days in the
   table. For series 2026J (results day 2026-08-13) the window of `ER2` runs
   from 2026-08-13 to 2026-09-12 and that of `ER2P` from 2026-08-13 to
   2026-08-23.
4. `ER2P` is offered only for syllabuses at `ADV` level.
5. For `ER1`, `component_codes` must be empty. The enquiry covers every
   component of the syllabus for which the candidate was not absent, whatever
   its kind.
6. For `ER2`, `ER2P` and `ER3`, `component_codes` must name at least one
   component, each at most once. Each must be a component of the entry's
   syllabus, of a kind the service covers (see the table: coursework is never
   reviewed here; it is moderated, see `moderation.md`), and one for which the
   candidate was not absent.
7. An entry can have only one open enquiry at a time.

The new `Enquiry` has:

- `id`: `Q000001`, `Q000002` and so on across the whole board;
- `entry_id` and `service` as given;
- `component_codes`: the components covered, as a tuple in component order
  (the order of the syllabus table), whatever order they were given in;
- `requested_on`: today;
- `fee_pence`: the fee from `fees.md`. For `ER1` it is the fee once; for the
  other services it is the fee times the number of components covered;
- `old_grade`: the grade of the entry's result when the enquiry is made;
- `status` `open`, `new_grade` `None`, `fee_waived` `False` and
  `completed_on` `None`.

`ExamBoard.enquiries(entry_id=None)` lists enquiries sorted by id: all of
them, or those of one entry. An unknown entry raises `NotFound`.

## Completing an enquiry

`ExamBoard.complete_review(enquiry_id, marks)` records the outcome of an open
enquiry and returns it. `marks` is a dict from component code to the raw mark
the reviewer gave. An unknown enquiry raises `NotFound`; an enquiry that is
not open raises `ValidationError`.

For `ER1`, `ER2` and `ER2P`:

1. Every key of `marks` must be one of the enquiry's `component_codes`, and
   every value a raw mark allowed by `marks.md` for that component (a whole
   number from 0 to its maximum mark). Anything else raises `ValidationError`
   and changes nothing. A component the reviewer leaves out of `marks` keeps
   its mark. `marks` may be empty: the reviewer found nothing to change.
2. Each mark given replaces the raw mark of that component. This is the only
   way the mark of an entry that has a result can change; `record_mark` still
   refuses entries with a result.
3. The entry is graded again as `grading.md` says, with the boundaries in
   force today. The new result replaces the old one; its `graded_on` is today.
4. `new_grade` is the grade of the new result. The new grade may be better
   or worse than the old one, or the same. The board does not protect grades:
   a review that lowers the mark lowers the grade.
5. `fee_waived` is `True` when `new_grade` differs from `old_grade`, and
   `False` otherwise.

For `ER3`, `marks` must be empty (`ValidationError` otherwise). Nothing is
marked again and the entry is not graded again. `new_grade` is `old_grade` and
`fee_waived` is `False`.

In every case the enquiry's `status` becomes `completed` and `completed_on`
is today.

The results list and the grade distribution always show the current result
of an entry, so they show the grade an enquiry gave.

## Example

Ann's entry for 3110 has raw marks 70 and 64, total 134, grade `C` with the
boundaries `A*` 180, `A` 160, `B` 140, `C` 120, `D` 100, `E` 80. On
2026-08-20 her centre asks for `ER2P` on component 02 (fee 63.10). The
reviewer gives 02 the mark 71: the total becomes 141, the grade `B`, and the
fee is waived. Had the reviewer given 61 instead, the total would have been
131, the grade still `C`, and the fee of 63.10 would stand.
