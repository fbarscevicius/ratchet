# Grading

## Boundaries

After marking, the board's awarding committee sets grade boundaries for each
syllabus in each series. A boundary is the lowest total that earns a grade.

`ExamBoard.set_boundaries(syllabus_code, series_code, boundaries)` records the
boundaries of a syllabus in a series. `boundaries` is a dict from grade to the
boundary total, for example for an `ADV` syllabus:

    {"A*": 180, "A": 160, "B": 140, "C": 120, "D": 100, "E": 80}

The syllabus and series must exist (`NotFound`). `ValidationError` is raised
unless all of these hold:

- the keys are exactly the grades of the syllabus' level, no more and no fewer
  (`U` and `X` have no boundary);
- every boundary is a whole number from 1 to the syllabus maximum;
- going from the best grade to the lowest, every boundary is strictly lower
  than the one before it.

Setting boundaries again replaces them. Results already made are not changed;
an entry graded again uses the new boundaries.
`ExamBoard.boundaries(syllabus_code, series_code)` returns them and raises
`NotFound` when none are set.

## Grading an entry

`ExamBoard.grade_entry(entry_id)` grades one entry, stores its `Result` and
returns it.

1. An unknown entry raises `NotFound`. A withdrawn entry cannot be graded and
   raises `ValidationError`.
2. Every component of the syllabus must have a mark, else `ValidationError`.
3. The boundaries of the syllabus in the entry's series must be set, else
   `ValidationError`.
4. When the candidate was absent from every component, the result is grade
   `X` with total 0. Boundaries are not looked at.
5. Otherwise the total is worked out as `marks.md` says, and the grade is the
   best grade whose boundary the total reaches; a total equal to a boundary
   reaches it. A total below the lowest boundary is `U`.

A candidate absent from some components but not all is graded on the total of
the components they sat; the absent components count 0.

The `Result` records the entry id, the total, the grade and `graded_on`,
today. The entry's status becomes `resulted`. An entry that already has a
result can be graded again, for example after its boundaries change; the new
result replaces the old one.

`ExamBoard.result(entry_id)` returns the stored result and raises `NotFound`
when the entry has none.
