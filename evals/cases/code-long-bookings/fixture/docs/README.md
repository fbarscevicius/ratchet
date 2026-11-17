# Marlow Hall Hire booking library: documentation

This directory holds the product specification, the decision log and the issue
tracker for the `bookings` package.

Files:

- `api.md`: public names and signatures. These stay as they are.
- `availability.md`: opening hours, conflicts, notice, free slot search.
- `pricing.md`: how a price is built from hours, surcharge and extras.
- `discounts.md`: discount types and how they combine.
- `cancellation.md`: fees and refunds.
- `invoicing.md`: invoice lines, tax, numbering, money formatting.
- `rooms.md`: the room kinds and rules that belong to one kind.
- `customers.md`: customer tiers.
- `holidays.md`: public holiday dates.
- `storage.md`: what the JSON store keeps.
- `cli.md`: the command line tool.
- `CHANGELOG.md`: the log of product decisions.
- `issues/`: one file per issue, each with a status.

## How to read these files together

1. The specification files were last edited in December 2025. The decision log
   in `CHANGELOG.md` is newer and wins wherever a spec file says something
   different. Between two log entries about the same rule, the later entry wins.
2. A rule in one file and an exception in another file both apply. The
   exception covers only the cases it names.
3. An issue with status `open` is work to do. An issue with status `wontfix` or
   `superseded` is not to be implemented. Its file says why.
4. Behaviour that no document and no open issue mentions stays as it is today.
5. All amounts are integers in minor units (pence). Whenever a percentage of an
   amount is taken, the result is rounded half up (a half goes to the larger
   magnitude) once, at the step named in the rule, and never again.
6. Time of day always means venue local time, the venue's fixed offset from
   UTC in minutes (`Venue.utc_offset_minutes`), unless a rule says UTC.
