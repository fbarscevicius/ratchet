# Public API

Everything listed here is public. Names, argument order, argument names,
default values, field names, field order and return types stay exactly as
listed. New work may add names and fields; it may not rename, reorder or
remove the ones below. Entries marked "(release 1)" were added in release 1,
entries marked "(release 2)" in release 2. Entries marked "(release 3)" are
new in release 3 and must be added as listed.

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
| `Mark` | `entry_id`, `component_code`, `raw=None`, `absent=False`, `centre_raw=None` (release 2) | no |
| `Result` | `entry_id`, `total`, `grade`, `graded_on` | yes |
| `ResultRow` | `candidate_number`, `name`, `syllabus_code`, `total`, `grade` | yes |
| `Paper` | `ref`, `day`, `session`, `minutes` | yes |
| `Clash` | `day`, `session`, `refs` | yes |
| `InvoiceLine` (release 1) | `entry_id`, `code`, `description`, `amount_pence` | yes |
| `Invoice` (release 1) | `number`, `centre_number`, `series_code`, `issued_on`, `lines`, `total_pence` | yes |
| `GradeCount` (release 1) | `grade`, `count`, `cumulative_tenths` | yes |
| `Enquiry` (release 2) | `id`, `entry_id`, `service`, `component_codes`, `requested_on`, `fee_pence`, `old_grade`, `status="open"`, `new_grade=None`, `fee_waived=False`, `completed_on=None` | no |
| `Moderation` (release 2) | `centre_number`, `series_code`, `syllabus_code`, `component_code`, `sample`, `adjustment`, `moderated_on` | yes |
| `Arrangement` | `code`, `description`, `extra_time`, `separate_room` | yes |
| `RoomCount` | `room`, `candidates`, `invigilators` | yes |
| `Consideration` (release 3) | `entry_id`, `reason_code`, `percent`, `granted_on` | yes |
| `CertificateLine` (release 3) | `syllabus_code`, `title`, `level`, `grade` | yes |
| `Certificate` (release 3) | `number`, `centre_number`, `candidate_number`, `name`, `series_code`, `issued_on`, `lines`, `status="issued"` | no |

- `Syllabus.components` is a tuple of `Component` in the order of the table in
  `syllabuses.md`. `Syllabus.component(code)` returns one component and raises
  `NotFound`. `Syllabus.maximum` is the sum of the weighted maxima of its
  components.
- `Candidate.arrangements` is a tuple of access arrangement codes, kept as
  given.
- `Entry.status` is one of `entered`, `withdrawn` and `resulted`.
  `Entry.fee_band` is one of `standard`, `late` and `very_late`.
- `Mark.centre_raw` is set by moderation (`moderation.md`); it is `None` for
  every mark that has not been moderated.
- `Paper.ref` is a component reference such as `3110/01`; `Paper.session` is
  `AM` or `PM`; `Paper.minutes` is the length of the paper. `Clash.refs` is a
  tuple of component references.
- `Invoice.lines` is a tuple of `InvoiceLine`. `InvoiceLine.entry_id` is
  `None` on a line that belongs to no entry (release 3, `certificates.md`).
- `Arrangement.extra_time` is a whole percentage; `Arrangement.separate_room`
  is a `bool`. `RoomCount.room` is one of `hall`, `extra` and `separate`.
- `Certificate.lines` is a tuple of `CertificateLine`. `Certificate.status`
  is one of `issued`, `cancelled` and `replaced`.
- `Enquiry.component_codes` and `Moderation.sample` are tuples of text.
  `Enquiry.status` is `open` or `completed`.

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
boundaries, invoices, enquiries, moderations, every field of every mark and,
from release 3, considerations and certificates, and continues every
numbering sequence where it stopped.
A file that is not a valid store raises `StorageError`.

## exams.timetable

The timetable module is described in `timetable.md`. Its public names:

- `SESSIONS`: dict from session (`AM`, `PM`) to its start time.
- `paper(series_code, ref) -> Paper`
- `papers_on(series_code, day) -> list[Paper]`
- `starts_at(paper) -> str`
- `ends_at(paper) -> str`
- `candidate_papers(store, centre_number, candidate_number, series_code) -> list[Paper]`
- `clashes(store, centre_number, candidate_number, series_code) -> list[Clash]`
- `daily_minutes(store, centre_number, candidate_number, series_code, day) -> int`
- `long_days(store, centre_number, candidate_number, series_code) -> list[date]`

## exams.access

Access arrangements are described in `access-arrangements.md`. Public names:

- `ARRANGEMENTS`: dict from arrangement code to `Arrangement`.
- `arrangement(code) -> Arrangement`
- `extra_time(arrangements) -> int`
- `needs_separate_room(arrangements) -> bool`
- `adjusted_minutes(minutes, arrangements) -> int`

## exams.invigilation

Rooms and invigilators are described in `invigilation.md`. Public names:

- `ROOMS`: the tuple `("hall", "extra", "separate")`.
- `room_for(arrangements) -> str`
- `invigilators_for(room, candidates) -> int`
- `session_candidates(store, centre_number, series_code, day, session) -> list[Candidate]`
- `room_plan(store, centre_number, series_code, day, session) -> list[RoomCount]`
- `duty(store, centre_number, series_code, day) -> int`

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
- `grade_distribution(syllabus_code, series_code, centre_number=None) -> list[GradeCount]` (release 1; `centre_number` is new in release 2)
- `request_review(entry_id, service, component_codes=()) -> Enquiry` (release 2)
- `complete_review(enquiry_id, marks) -> Enquiry` (release 2)
- `enquiries(entry_id=None) -> list[Enquiry]` (release 2)
- `moderation_sample(centre_number, series_code, syllabus_code, component_code) -> list[str]` (release 2)
- `record_moderation(centre_number, series_code, syllabus_code, component_code, moderator_marks) -> Moderation` (release 2)
- `apply_consideration(entry_id, reason_code) -> Consideration` (release 3)
- `consideration(entry_id) -> Consideration` (release 3)
- `certificate(centre_number, candidate_number, series_code) -> Certificate` (release 3)
- `certificates(centre_number, candidate_number, series_code) -> list[Certificate]` (release 3)
- `replace_certificate(certificate_number) -> Certificate` (release 3)

Getters raise `NotFound` for an unknown centre, candidate, entry, syllabus,
series, invoice, enquiry, consideration or certificate.

## exams.cli

`main(argv=None, out=None, err=None) -> int`. `out` and `err` are text
streams.
