# Marks

## Recording a mark

`ExamBoard.record_mark(entry_id, component_code, raw=None, absent=False)`
records the mark of one component of an entry and returns the `Mark`. Written
and practical components are marked by the board's examiners; coursework is
marked by the centre and sent in. All three are recorded the same way.

A mark is either a raw mark or an absence:

- With `absent=False`, `raw` must be a whole number (an `int`, not a `bool`)
  from 0 to the component's maximum mark, both included.
- With `absent=True`, `raw` must be `None`: the candidate did not sit the
  component and has no mark.

`record_mark` raises `ValidationError` when:

- the entry is withdrawn, or already has a result;
- the syllabus of the entry has no component with that code;
- `raw` is missing without `absent=True`, or given with `absent=True`;
- `raw` is not a whole number, is negative, or is above the component's
  maximum mark.

An unknown entry raises `NotFound`. Recording a mark for a component that
already has one replaces it. `ExamBoard.marks(entry_id)` lists the marks of an
entry sorted by component code.

## Weighted marks

The board does not add raw marks together, because components have different
maximum marks and carry different shares of the syllabus. Each raw mark is
first scaled to the component's weighted maximum:

    weighted mark = raw mark x weighted maximum / maximum mark

The weighted mark is rounded to a whole mark as `README.md` says. For example
a raw mark of 41 on `3160/01` (maximum 80, weighted maximum 100) is 51.25 and
counts as 51; a raw mark of 42 is 52.5 and counts as 52.

An absent component has a weighted mark of 0.

## The total

The total of an entry is the sum of the weighted marks of its components,
each weighted mark already rounded.

The total is computed only when every component of the syllabus has a mark
(a raw mark or an absence). `grading.md` says how the total becomes a grade.
