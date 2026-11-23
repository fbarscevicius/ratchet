# Invoices (release 1, extended in release 2)

The finance office invoices each centre for each series. An invoice is a
statement of everything the centre owes for that series on the day it is
issued. New module: `exams/invoices.py`. Issue: EX-101.

## Issuing an invoice

`ExamBoard.issue_invoice(centre_number, series_code)` issues an invoice, stores
it and returns it.

- The centre and the series must exist (`NotFound`).
- Invoices are numbered `INV-000001`, `INV-000002` and so on across the whole
  board, in the order they are issued.
- `issued_on` is today.
- An invoice can be issued at any time and as often as the finance office
  likes. Each one is a full statement on its own day and gets a new number;
  issuing one does not change any earlier invoice.
- An invoice with no lines is still issued, with total 0.

`ExamBoard.invoice(number)` returns a stored invoice and raises `NotFound` for
an unknown number. A `JsonStore` keeps invoices and the invoice numbering
across reopening.

## Invoice lines

The lines of an invoice come from the centre's entries in the series. Entries
are taken in the order of `ExamBoard.entries`: by candidate number, then
syllabus code, then entry id. For each entry:

1. An entry withdrawn on or before the series' entry deadline is not charged
   and gives no line.
2. Every other entry gives an entry fee line: `entry_id` is the entry's id,
   `code` is the entry fee code of its syllabus (`fees.md`), `description` is
   the syllabus title, and `amount_pence` is the entry fee.
3. An entry in fee band `late` gives a second line, straight after its entry
   fee line, with code `LATE`, description `Late entry` and the `LATE`
   surcharge. An entry in fee band `very_late` gives a second line with code
   `VLATE`, description `Very late entry` and the `VLATE` surcharge of that
   entry.

An entry withdrawn after the entry deadline is charged in full: its entry fee
line, and its surcharge line if its fee band has one, appear as for an entry
that was not withdrawn.

## Enquiry lines (release 2)

After the lines of all the entries come the lines of the enquiries about
results (`enquiries.md`) made on the centre's entries in the series, one line
per enquiry, in order of enquiry id (issue EX-204):

- `entry_id` is the enquiry's entry, `code` is the service code, `description`
  is the name of the service (for example `Review of marking`) and
  `amount_pence` is the enquiry's `fee_pence`.
- An enquiry whose fee is waived gives no line.
- An open enquiry is charged: its fee is owed until the outcome waives it. An
  invoice issued after the outcome no longer shows a waived fee.

`total_pence` is the sum of `amount_pence` over all lines. Invoices carry no
tax: examination fees are exempt.

## Example

Centre 41207 has two candidates in series 2026J. Candidate 0001 was entered
for 3110 on 2026-02-10 and for 2170 on 2026-03-02. Candidate 0002 was entered
for 2100 on 2026-04-15 and for 3160 on 2026-01-20, and the 3160 entry was
withdrawn on 2026-02-01. The invoice has these lines:

| entry_id | code | amount |
| --- | --- | --- |
| entry of 0001 for 2170 | E2170 | 45.10 |
| entry of 0001 for 2170 | LATE | 18.00 |
| entry of 0001 for 3110 | E3110 | 118.60 |
| entry of 0002 for 2100 | E2100 | 38.70 |
| entry of 0002 for 2100 | VLATE | 19.35 |

The total is 239.75. The withdrawn 3160 entry gives no line.
