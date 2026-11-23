# Special consideration (release 3)

A candidate who was ill, bereaved or otherwise disadvantaged at the time of
the examinations can be given special consideration: a small number of marks
added to the papers they sat. New module: `exams/consideration.py`.
Issue: EX-301.

## Reasons and uplifts

The centre applies with one reason code. The uplift is a percentage of the
maximum mark of each paper.

| Code | Reason | Uplift |
| --- | --- | --- |
| SC01 | Terminal illness of the candidate | 5% |
| SC02 | Death of a parent, brother, sister or child in the six months before the examination | 5% |
| SC03 | Serious illness of the candidate at the time of the examination | 4% |
| SC04 | Serious disturbance during the examination, such as an evacuation | 4% |
| SC05 | Domestic crisis on the day of the examination | 3% |
| SC06 | Accident or injury affecting the candidate's writing hand | 3% |
| SC07 | Death of another close relative in the six months before the examination | 3% |
| SC08 | Serious illness of a parent, brother or sister | 3% |
| SC09 | Traumatic incident witnessed by the candidate in the month before the examination | 3% |
| SC10 | Minor illness of the candidate on the day of the examination | 2% |
| SC11 | Minor disturbance during the examination | 2% |
| SC12 | Death of a more distant relative or a friend | 2% |
| SC13 | Hay fever or asthma on the day of the examination | 1% |
| SC14 | Noise outside the examination room | 1% |
| SC15 | Court appearance of the candidate in the week before the examination | 1% |
| SC16 | Wrong paper handed out and replaced during the session | 1% |

## Applying

`ExamBoard.apply_consideration(entry_id, reason_code)` grants special
consideration to an entry and returns the `Consideration`. An unknown entry
raises `NotFound`. `ValidationError` is raised when:

- the reason code is not in the table;
- the entry is withdrawn;
- today is not from the first examination day of the entry's series to the
  day before its results day (for series 2026J, from 2026-05-11 to
  2026-08-12);
- the entry already has a consideration in force whose uplift is equal to or
  higher than the uplift of the new reason.

An entry has at most one consideration in force. A new application whose
uplift is higher than that of the consideration in force replaces it.

The `Consideration` holds the entry id, the reason code, the uplift as a
whole percentage (`percent`) and `granted_on`, today. The store keeps it.
`ExamBoard.consideration(entry_id)` returns the consideration in force and
raises `NotFound` when the entry has none.

## How the uplift changes grading

This extends `marks.md`, "Weighted marks", and `grading.md`, step 5.

1. For each written or practical component of the entry with a raw mark, the
   uplift in marks is the component's maximum mark times the percentage,
   divided by 100 and rounded to a whole mark as `README.md` says. For
   example 4% of a maximum of 110 is 4.4, so 4 marks; 3% of 70 is 2.1, so 2
   marks; 5% of 50 is 2.5, so 2 marks.
2. The uplift is added to the raw mark, and the sum is kept at or below the
   component's maximum mark: a raw mark of 99 out of 100 with a 3-mark uplift
   counts as 100.
3. The weighted mark of the component is then worked out from that sum
   instead of the raw mark, as `marks.md` says.

Coursework components get no uplift: the centre marked them over the course
and took the candidate's circumstances into account. Absent components get no
uplift and keep a weighted mark of 0. An entry whose candidate was absent
from every component is still graded `X`.

The uplift is used only when the entry is graded. The marks themselves do not
change: `ExamBoard.marks` still shows the raw marks the examiners gave, and
reviews (`enquiries.md`) and moderation work on those raw marks.

When consideration is granted to an entry that already has a result, the
entry is graded again at once, with the boundaries in force today; the new
result's `graded_on` is today. An entry without a result gets the uplift when
it is graded.

## Reviews of an entry with consideration

The consideration stays in force when a review of marking changes a mark
(issue EX-310). When `complete_review` grades the entry again, the uplift is
added to the reviewer's new raw mark in the same way.

## Example

Ann's entry for 3110 has raw marks 70 and 64, total 134, grade `C`, with the
boundaries `A*` 180, `A` 160, `B` 140, `C` 120, `D` 100, `E` 80. On
2026-06-10 she is granted SC05, 3%. Both papers have maximum 100, so each gets
3 marks: they count as 73 and 67, the total becomes 140 and the grade `B`.
`marks` still shows 70 and 64.
