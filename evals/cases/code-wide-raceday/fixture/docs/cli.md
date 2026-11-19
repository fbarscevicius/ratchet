# Command line tool

`python3 -m raceday.cli COMMAND ARGS` or `raceday.cli.main(argv, out, err)`.

| Command | Prints |
| --- | --- |
| `time SECONDS` | the time written by `format_time`, for example `0:19:58` |
| `seconds TEXT` | the number of seconds `parse_time` reads from `TEXT` |
| `category BORN SEX DAY` | the category code on `DAY` (dates as `YYYY-MM-DD`) |

Each command prints one line to `out` and returns 0. A bad command or a bad
argument prints one line starting `error:` to `err` and returns 2.
