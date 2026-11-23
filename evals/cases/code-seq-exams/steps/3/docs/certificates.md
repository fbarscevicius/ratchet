# Certificates (release 3)

Six weeks after results day the board prints a certificate for every
candidate who earned at least one grade in the series. New module:
`exams/certificates.py`. Issue: EX-302.

## Issuing a certificate

`ExamBoard.certificate(centre_number, candidate_number, series_code)` returns
the candidate's certificate for the series, issuing it when needed. An
unknown candidate or series raises `NotFound`. `ValidationError` is raised
when:

- today is before the day 42 days after the series' results day (for series
  2026J certificates are issued from 2026-09-24);
- the certificate would have no lines.

The lines of a certificate are worked out from the candidate's entries in the
series that have a result:

- one `CertificateLine` per entry whose grade is a grade of the syllabus'
  level, with the syllabus code, the syllabus title, the level and the grade;
- entries graded `U` or `X` are left out, and so are entries without a
  result and withdrawn entries;
- `ADV` lines come before `STD` lines; within a level, lines are sorted by
  syllabus code.

The first call for a candidate and series issues a new certificate: the next
number `CERT-000001`, `CERT-000002` and so on across the whole board,
`centre_number`, `candidate_number`, the candidate's `name`, `series_code`,
`issued_on` today, the lines as a tuple, and `status` `issued`. The store
keeps it.

A later call for the same candidate and series looks at the certificate with
status `issued`:

- When its lines are the same as the lines worked out today, it is returned
  unchanged.
- When they differ, because a grade has changed since the certificate was
  issued (the awarding committee can grade an entry again after changing its
  boundaries, see `grading.md`), that certificate's status becomes
  `cancelled`, and a new certificate is issued with the next number, today's
  date and the new lines, and returned. This costs the centre nothing.

`ExamBoard.certificates(centre_number, candidate_number, series_code)` lists
every certificate of the candidate for the series, whatever its status,
sorted by number. An unknown candidate or series raises `NotFound`.

## Replacement certificates

A centre whose candidate lost a certificate can ask for a replacement.
`ExamBoard.replace_certificate(certificate_number)` issues it and returns it.
An unknown number raises `NotFound`; a certificate whose status is not
`issued` raises `ValidationError`. The replacement is a new certificate with
the next number, `issued_on` today, and the same candidate, series and lines
as the certificate it replaces. The old certificate's status becomes
`replaced`.

## Replacement fee on the invoice

A replacement certificate is charged the `CERTR` fee in `fees.md` (issue
EX-303). This extends `invoices.md`: after the enquiry lines, the centre's
invoice for the series has one line for each replacement certificate issued
for one of the centre's candidates in that series, in order of the
replacement's number. The line has `entry_id` `None`, `code` `CERTR`,
description `Replacement certificate` and `amount_pence` 3800. A certificate
issued again because a grade changed gives no line.
