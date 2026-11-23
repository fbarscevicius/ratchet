# Fellmoor Examinations Board library: documentation

The `exams` package runs the examinations office of the Fellmoor Examinations
Board. Schools and colleges register with the board as centres, enter their
candidates for syllabuses in an examination series, and send in the marks of
their coursework. The board marks the written papers, sets grade boundaries,
grades every entry and releases the results to the centres.

Release 1 adds two features, each described in its own file: invoices for
centres and the grade distribution of a syllabus. Every other file describes
the system as it already stands, and the code must follow it.

Files in this directory:

- `api.md`: public names, signatures and fields.
- `syllabuses.md`: levels, grades, component kinds and the table of
  syllabuses and their components.
- `centres.md`: centres, candidates and candidate numbers.
- `entries.md`: series, entries, fee bands and withdrawals.
- `marks.md`: recording marks, absence, weighted marks and totals.
- `grading.md`: grade boundaries and how an entry is graded.
- `results.md`: the results list of a centre.
- `fees.md`: the fee schedule.
- `cli.md`: the command line tool.
- Release 1:
  - `invoices.md`: invoices for centres.
  - `statistics.md`: the grade distribution of a syllabus.

The issue tracker is the `issues/` directory at the top of the repository, one
file per issue.

## How to read these files together

1. The documents describe the agreed behaviour. Where the code and a document
   differ, the document is right and the code is wrong, whether or not an
   issue mentions the difference.
2. A rule in one file and a rule in another file both apply. Where one file
   gives an exception to a rule of another file, the exception covers only the
   cases it names.
3. An issue with status `open` is work to do. An issue with status `wontfix`
   or `superseded` must not be implemented, in any form. Its file says why.
4. Behaviour that no document and no open issue describes stays as it is.

## Conventions

- Money is an integer number of pence. Amounts are written with two decimals,
  so `38.70` in a document means 3870 pence.
- Whenever a rule asks for a share of a number to be rounded to a whole
  number (whole pence, whole marks, tenths of a percent), an exact half goes to
  the even number: 12.5 becomes 12, 13.5 becomes 14 and -12.5 becomes -12.
  `exams.money.round_half_even(numerator, denominator)` does this. A rule
  rounds once, at the step it names, and never earlier.
- Dates are calendar dates (`datetime.date`). "Today" is the date the injected
  clock reports. "From A to B" includes both A and B.
- Candidate numbers, centre numbers, syllabus codes and component codes are
  text, never integers, and keep their leading zeros.
- A component is referred to as `<syllabus code>/<component code>`, for
  example `3110/02` for paper 02 of syllabus 3110.
