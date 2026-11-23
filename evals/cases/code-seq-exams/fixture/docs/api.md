# Public API

Everything listed here is public. Names, argument order, argument names,
default values, field names, field order and return types stay exactly as
listed. New work may add names and fields; it may not rename, reorder or
remove the ones below. Entries marked "(release 1)" are new in release 1 and
must be added as listed.

## exams.errors

`ExamsError(Exception)` is the base of every package error. Its subclasses are
`ValidationError`, `NotFound` and `StorageError`. `EntryClosed` is a subclass
of `ValidationError`.

## exams.models

Records marked frozen cannot be changed after they are made.

| Record | Fields, in order | Frozen |
| --- | --- | --- |
| `Component` | `code`, `title`, `kind`, `max_mark`, `weighted_max` | yes |
| `Syllabus` | `code`, `title`, `level`, `components` | yes |
| `Series` | `code`, `entry_deadline`, `late_deadline`, `first_exam`, `results_on` | yes |
| `Centre` | `number`, `name` | yes |
| `Candidate` | `centre_number`, `number`, `name`, `born_on`, `arrangements=()` | yes |
| `Entry` | `id`, `centre_number`, `candidate_number`, `syllabus_code`, `series_code`, `entered_on`, `fee_band="standard"`, `status="entered"`, `withdrawn_on=None` | no |
| `Mark` | `entry_id`, `component_code`, `raw=None`, `absent=False` | no |
| `Result` | `entry_id`, `total`, `grade`, `graded_on` | yes |
| `ResultRow` | `candidate_number`, `name`, `syllabus_code`, `total`, `grade` | yes |
| `InvoiceLine` (release 1) | `entry_id`, `code`, `description`, `amount_pence` | yes |
| `Invoice` (release 1) | `number`, `centre_number`, `series_code`, `issued_on`, `lines`, `total_pence` | yes |
| `GradeCount` (release 1) | `grade`, `count`, `cumulative_tenths` | yes |

- `Syllabus.components` is a tuple of `Component` in the order of the table in
  `syllabuses.md`. `Syllabus.component(code)` returns one component and raises
  `NotFound`. `Syllabus.maximum` is the sum of the weighted maxima of its
  components.
- `Candidate.arrangements` is a tuple of access arrangement codes, kept as
  given.
- `Entry.status` is one of `entered`, `withdrawn` and `resulted`.
  `Entry.fee_band` is one of `standard`, `late` and `very_late`.
- `Invoice.lines` is a tuple of `InvoiceLine`.

## exams.catalogue

- `syllabus(code) -> Syllabus`, raises `NotFound`.
- `all_syllabuses() -> list[Syllabus]`, sorted by code.
- `component(syllabus_code, component_code) -> Component`, raises `NotFound`.
- `grades_for(level) -> tuple[str, ...]`, best grade first, without `U` and
  `X`.
- `ref(syllabus_code, component_code) -> str` and `split_ref(text)`.

## exams.series

`series(code) -> Series` (raises `NotFound`) and `all_series()`.

## exams.money

`round_half_even(numerator, denominator)`, `percent_bp(amount, basis_points)`,
`format_pence(pence)` and `parse_pence(text)`.

## exams.clock

`Clock().today()`, and `FixedClock(day)` with `today()`, `set(day)` and
`advance(days=1)`.

## exams.storage

`InMemoryStore()` and `JsonStore(path)` have the same methods. A `JsonStore`
writes its file after every change. A `JsonStore` opened again on the same path
holds every record the store held when it last changed, including grade
boundaries and, from release 1, invoices, and continues every numbering
sequence where it stopped. A file that is not a valid store raises
`StorageError`.

## exams.service

`ExamBoard(store, clock)`. Its methods:

- `add_centre(number, name) -> Centre`
- `register_candidate(centre_number, name, born_on, arrangements=()) -> Candidate`
- `get_candidate(centre_number, candidate_number) -> Candidate`
- `candidates(centre_number) -> list[Candidate]`
- `enter(centre_number, candidate_number, syllabus_code, series_code) -> Entry`
- `withdraw(entry_id) -> Entry`
- `get_entry(entry_id) -> Entry`
- `entries(centre_number, series_code) -> list[Entry]`
- `record_mark(entry_id, component_code, raw=None, absent=False) -> Mark`
- `marks(entry_id) -> list[Mark]`
- `set_boundaries(syllabus_code, series_code, boundaries) -> None`
- `boundaries(syllabus_code, series_code) -> dict[str, int]`
- `grade_entry(entry_id) -> Result`
- `result(entry_id) -> Result`
- `results(centre_number, series_code) -> list[ResultRow]`
- `issue_invoice(centre_number, series_code) -> Invoice` (release 1)
- `invoice(number) -> Invoice` (release 1)
- `grade_distribution(syllabus_code, series_code) -> list[GradeCount]` (release 1)

Getters raise `NotFound` for an unknown centre, candidate, entry, syllabus,
series or invoice.

## exams.cli

`main(argv=None, out=None, err=None) -> int`. `out` and `err` are text
streams.
