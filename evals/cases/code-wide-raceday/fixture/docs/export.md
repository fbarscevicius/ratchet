# CSV result and start lists

The league website takes results and start lists as CSV text. Export lives in
the new module `raceday/export.py`.

## Format

- The first line is the header, with the column names below in that order.
- Every line, the last one included, ends with a single `\n`.
- A field that holds a comma, a double quote or a line break is put in double
  quotes, and a double quote inside it is written twice. No other field is
  quoted. Python's `csv.writer` with `lineterminator="\n"` writes exactly this.
- An empty field is written as nothing between the commas.

## Result list

`results_csv(store, race_id) -> str`. Columns:
`Pos,Bib,Name,Club,Category,Cat Pos,Time`.

1. One row for each placing on the result list (`results.md`), in its order.
   `Pos` is the position, `Bib` the bib (empty when the entry has none),
   `Name` the runner's name, `Club` the runner's club, `Category` the
   category, `Cat Pos` the category position and `Time` the result time
   written by `format_time`.
2. Then one row for each entry with status `dnf`, with `DNF` in `Pos`.
3. Then one row for each entry with status `dq`, with `DQ` in `Pos`.

In the `DNF` and `DQ` rows, `Cat Pos` and `Time` are empty and the other
columns are filled as in step 1, with the runner's category on race day. Within
each of steps 2 and 3, rows are ordered by runner name, then by runner id.

## Start list

`start_list_csv(store, race_id) -> str`. Columns: `Bib,Name,Club,Category`.
One row for each entry of the race, with the runner's category on race day.
`Bib` is empty for an entry with no bib. Rows are ordered by bib, lowest first. Entries with no bib come after all
entries with one, ordered by runner name, then by runner id.

## Names

- `results_csv(store, race_id) -> str`
- `start_list_csv(store, race_id) -> str`

An unknown race raises `NotFound`.
