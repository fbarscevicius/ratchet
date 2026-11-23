# Moderation of coursework (release 2)

Coursework is marked by the centre. So that every centre marks to the same
standard, a board moderator marks a sample of each centre's work again and,
when the centre's marking is out of line, adjusts the marks of every
candidate of that centre on that component. New module:
`exams/moderation.py`. Issue: EX-202.

Moderation is done for one centre, one series, one syllabus and one
coursework component at a time. In this document those four together are
called a moderation unit.

## The population

The population of a moderation unit is the set of the centre's entries for
the syllabus in the series that are not withdrawn and whose mark for the
component is a raw mark (not an absence). Before a sample can be drawn,
every entry of the centre for the syllabus in the series that is not
withdrawn must have a mark for the component, raw or absent.

## Drawing the sample

`ExamBoard.moderation_sample(centre_number, series_code, syllabus_code,
component_code)` returns the candidate numbers of the sample, as a list.

- An unknown centre, series or syllabus raises `NotFound`.
- `ValidationError` is raised when the syllabus has no such component, when
  the component is not of kind `coursework`, when an entry that is not
  withdrawn has no mark for the component, or when the population is empty.

The size of the sample depends on the size of the population.

| Entries in the population | Sample size |
| --- | --- |
| 1 to 10 | all of them |
| 11 to 30 | 10 |
| 31 to 60 | 15 |
| 61 or more | 20 |

The sample is chosen so that it covers the whole range of the centre's
marks:

1. Put the population in order of the centre's raw mark, highest first;
   entries with the same mark are put in order of candidate number.
2. With `n` entries in the population and a sample of size `s`: when `s` is
   `n`, every entry is in the sample. Otherwise the sample is the entries at
   positions `p(0)`, `p(1)`, ..., `p(s - 1)` of that order, counting from 0,
   where `p(i) = i x (n - 1) / (s - 1)` rounded to a whole number as
   `README.md` says. The sample therefore always holds the highest and the
   lowest mark.
3. The list returned keeps the order of step 1.

For example with 12 entries and a sample of 10 the positions are 0, 1, 2, 4,
5, 6, 7, 9, 10 and 11 (`p(3)` is 33 / 9 = 3.67, which is 4, and `p(7)` is
77 / 9 = 8.56, which is 9).

Drawing the sample changes nothing; it can be drawn as often as needed and
gives the same list while the marks are unchanged.

## Recording the moderation

`ExamBoard.record_moderation(centre_number, series_code, syllabus_code,
component_code, moderator_marks)` records the moderator's marks for the
sample, adjusts the centre's marks and returns the `Moderation`.
`moderator_marks` is a dict from candidate number to the moderator's raw
mark.

The checks of `moderation_sample` apply. `ValidationError` is also raised,
and nothing is changed, when:

- the moderation unit has already been moderated;
- any entry of the population already has a result: moderation comes before
  grading;
- the keys of `moderator_marks` are not exactly the candidate numbers of the
  sample;
- a moderator's mark is not a raw mark allowed by `marks.md` for the
  component.

The adjustment is worked out from the differences between the moderator's
mark and the centre's mark of each sampled entry (moderator minus centre):

1. The tolerance is 5% of the component's maximum mark, rounded to a whole
   mark as `README.md` says. For a component with maximum mark 50 the
   tolerance is 2.5, which is 2; for one with maximum 70 it is 3.5, which
   is 4.
2. When every difference is within the tolerance (its size is at most the
   tolerance), the centre's marking is accepted and the adjustment is 0.
3. Otherwise the adjustment is the mean of all the differences of the sample,
   rounded to a whole mark as `README.md` says. It may be negative.

Then every mark of the population is moderated, including the marks of the
sampled entries: the mark's `centre_raw` becomes the mark the centre sent in,
and its `raw` becomes the centre's mark plus the adjustment, kept within 0
and the component's maximum mark (a result below 0 becomes 0, one above the
maximum becomes the maximum). This is done even when the adjustment is 0, so
that `centre_raw` shows the mark was moderated. The moderator's own marks are
not stored as raw marks; they only decide the adjustment. Absent marks are
not changed.

The `Moderation` record holds the four codes of the moderation unit, the
sample as a tuple in the order of `moderation_sample`, the adjustment and
`moderated_on`, today. The store keeps it; a `JsonStore` keeps it across
reopening.

## After moderation

A moderated mark cannot be changed with `record_mark`: recording a mark for a
component of an entry whose mark for that component has been moderated
raises `ValidationError`. Grading uses `raw`, the moderated mark.

## Example

A centre has 4 entries for 2150, with Fieldwork (02, maximum 40) marks 36,
30, 22 and 15. The population is 4, so all 4 are sampled. The tolerance is
2. The moderator gives 33, 26, 21 and 13: the differences are -3, -4, -1 and
-2. Two are outside the tolerance, so the adjustment is the mean of the four,
-10 / 4 = -2.5, which is -2. The marks become 34, 28, 20 and 13, with
`centre_raw` 36, 30, 22 and 15.
