`report.py` sums the numeric columns of a CSV file (try `python3 report.py sample.csv`). Two things need doing.

1. Quoted fields are handled wrongly. The script splits lines on commas, so a field like `"Smith, J"` shifts every column after it, and a quoted field that contains a line break is cut in two. Parse the file as proper CSV (standard quoting rules, quoted commas, quoted line breaks, doubled quotes).

2. Add `--group-by COLUMN`: `python3 report.py FILE --group-by COLUMN`. The flag may also come before the file name.

Rules, all of which must hold:

- Without the flag the output is exactly what it is today: one line `name: total` for each numeric column, in header order. A column is numeric when every non-empty cell is an integer; empty cells count as 0. Rows shorter than the header count as having empty cells for the missing columns.
- With the flag, print the result as CSV on stdout, one line per group, using the standard csv module conventions (fields quoted only when needed). The first line is the header: the group-by column name, then the numeric columns in header order, excluding the group-by column itself even if it looks numeric. Then one line per distinct value of the group-by column, sorted ascending by that value as a plain string comparison (so `""` sorts first and `"B"` before `"a"`), holding that value followed by the per-group sum of each numeric column. Which columns are numeric is decided over the whole file, not per group.
- An empty file (zero bytes) prints nothing and exits 0, with or without the flag.
- If the column named in `--group-by` is not in the header, print a message that includes the column name to stderr, print nothing to stdout, and exit with code 2.

Use only the Python standard library. Tests I will run afterwards cover the behaviours described here, including `sample.csv` output.
