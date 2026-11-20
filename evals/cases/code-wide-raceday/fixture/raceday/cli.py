"""Command line tool: python3 -m raceday.cli COMMAND ARGS."""

import sys
from datetime import date

from .categories import category_for
from .errors import RaceError
from .timefmt import format_time, parse_time


def _time(args):
    (seconds,) = args
    return format_time(int(seconds))


def _seconds(args):
    (text,) = args
    return str(parse_time(text))


def _category(args):
    born, sex, day = args
    return category_for(date.fromisoformat(born), sex, date.fromisoformat(day))


COMMANDS = {"time": _time, "seconds": _seconds, "category": _category}


def main(argv=None, out=None, err=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    out = sys.stdout if out is None else out
    err = sys.stderr if err is None else err
    if not argv or argv[0] not in COMMANDS:
        err.write("error: unknown command\n")
        return 2
    try:
        line = COMMANDS[argv[0]](argv[1:])
    except (RaceError, ValueError) as exc:
        err.write(f"error: {exc or 'bad arguments'}\n")
        return 2
    out.write(line + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
