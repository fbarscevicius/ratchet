# Tarnside league race library: documentation

The `raceday` package runs entries and results for the races of the Tarnside
Running League: clubs, runners, races, entries, finish times, age categories
and the result list. This release adds six features, each described in its own
file.

Files in this directory:

- `api.md`: public names, signatures and fields of the existing package.
- `entries.md`: clubs, runners, races and entries.
- `categories.md`: age on race day and age categories.
- `results.md`: finish times, penalties and the result list.
- `reports.md`: the race report and category winners.
- `records.md`: course records.
- `import.md`: importing entries from the online entry form.
- `cli.md`: the command line tool.
- `shared-rules.md`: two rules that apply to every feature of this release.
- The six features of this release:
  - `age-grading.md`: age-graded times and percentages.
  - `teams.md`: club team scoring.
  - `series.md`: the league series standings.
  - `fees.md`: entry fees and takings.
  - `bibs.md`: race number allocation.
  - `export.md`: CSV result and start lists.

The issue tracker is the `issues/` directory at the top of the repository, one
file per issue.

## How to read these files together

1. The documents describe the agreed behaviour. Where the code and a document
   differ, the document is right and the code is wrong.
2. `shared-rules.md` applies on top of each feature file. A feature file does
   not repeat it.
3. An issue with status `open` is work to do. An issue with status `wontfix`
   must not be implemented, in any form. Its file says why.
4. Behaviour that no document and no open issue describes stays as it is.

## Conventions

- Money is an integer number of pence. Amounts are written with two decimals,
  so `12.50` in a document means 1250 pence.
- Times are whole seconds. A time is written `H:MM:SS`, so `0:19:58` is 1198
  seconds.
- Whenever a rule asks for a division or a share of an amount to be rounded to
  a whole number, an exact half goes to the even number: 12.5 becomes 12, 13.5
  becomes 14. `raceday.money.round_half_even` does this.
- Dates are calendar dates (`datetime.date`). "Today" is the date the injected
  clock reports.
- Sex is `"M"` or `"F"`.
