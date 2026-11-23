# The command line tool

`exams.cli.main(argv=None, out=None, err=None)` runs the `exams` command line
tool. `argv` is the list of arguments without the program name (the process
arguments when `None`). Normal output goes to `out`, error messages to `err`
(standard output and standard error when `None`).

    exams [--today YYYY-MM-DD] <command> [arguments]

`--today` sets the date the board works with; without it the tool uses the
real calendar. Every command that takes `STORE` opens a `JsonStore` at that
path.

## Commands

| Command | Arguments | Prints |
| --- | --- | --- |
| `syllabuses` | none | one line per syllabus, by code: code, level, maximum and title |
| `entries` | `STORE CENTRE SERIES` | one line per entry, in the order of `ExamBoard.entries`: entry id, candidate number, syllabus code, fee band and status |
| `results` (release 1) | `STORE CENTRE SERIES` | one line per row of `ExamBoard.results`, in its order: candidate number, syllabus code, total, grade and candidate name |
| `timetable` (release 2) | `STORE CENTRE CANDIDATE SERIES` | one line per paper of `timetable.candidate_papers`, in its order: day (`YYYY-MM-DD`), session, start time, end time and paper reference; then one line per clash of `timetable.clashes`, in its order: the word `CLASH`, day, session and the references of the clashing papers separated by single spaces |

The fields of a line are separated by two spaces. In the `syllabuses` command
the maximum is right-aligned in three characters. In every other command no
field is padded. For example a line of the `results` command is:

    0001  3110  134  C  Ann Lee

and lines of the `timetable` command are:

    2026-05-18  AM  09:00  10:45  2130/01
    2026-05-18  AM  09:00  11:15  3160/01
    CLASH  2026-05-18  AM  2130/01 3160/01

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | the command worked |
| 1 | the board refused the request; the message is written to `err` as `error: <message>` and nothing is written to `out` |
| 2 | the arguments are wrong: unknown command, missing argument or a date that is not `YYYY-MM-DD`; a message starting `usage error:` is written to `err` |

The `results` command before results day exits with 1, because
`ExamBoard.results` refuses the request. The `timetable` command for a
candidate that does not exist exits with 1 (release 2).
