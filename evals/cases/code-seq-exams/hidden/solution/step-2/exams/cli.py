"""The `exams` command line tool. See docs/cli.md."""

import argparse
import sys
from datetime import date

from . import catalogue, timetable
from .clock import Clock, FixedClock
from .errors import ExamsError
from .service import ExamBoard
from .storage import JsonStore


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise _UsageError(message)


class _UsageError(Exception):
    pass


def build_parser():
    parser = _Parser(prog="exams", add_help=False)
    parser.add_argument("--today", default=None)
    commands = parser.add_subparsers(dest="command", parser_class=_Parser)
    commands.add_parser("syllabuses", add_help=False)
    listing = commands.add_parser("entries", add_help=False)
    listing.add_argument("store")
    listing.add_argument("centre")
    listing.add_argument("series")
    listing = commands.add_parser("results", add_help=False)
    listing.add_argument("store")
    listing.add_argument("centre")
    listing.add_argument("series")
    listing = commands.add_parser("timetable", add_help=False)
    listing.add_argument("store")
    listing.add_argument("centre")
    listing.add_argument("candidate")
    listing.add_argument("series")
    return parser


def board_for(args):
    clock = FixedClock(date.fromisoformat(args.today)) if args.today else Clock()
    return ExamBoard(JsonStore(args.store), clock)


def cmd_syllabuses(args, out):
    for syllabus in catalogue.all_syllabuses():
        print(f"{syllabus.code}  {syllabus.level}  {syllabus.maximum:>3}  {syllabus.title}", file=out)
    return 0


def cmd_entries(args, out):
    board = board_for(args)
    for entry in board.entries(args.centre, args.series):
        print(f"{entry.id}  {entry.candidate_number}  {entry.syllabus_code}  {entry.fee_band}  {entry.status}",
              file=out)
    return 0


def cmd_results(args, out):
    board = board_for(args)
    rows = board.results(args.centre, args.series)
    for row in rows:
        print(f"{row.candidate_number}  {row.syllabus_code}  {row.total}  {row.grade}  {row.name}", file=out)
    return 0


def cmd_timetable(args, out):
    board = board_for(args)
    board.get_candidate(args.centre, args.candidate)
    lines = []
    for paper in timetable.candidate_papers(board.store, args.centre, args.candidate, args.series):
        lines.append(f"{paper.day.isoformat()}  {paper.session}  {timetable.starts_at(paper)}  "
                     f"{timetable.ends_at(paper)}  {paper.ref}")
    for clash in timetable.clashes(board.store, args.centre, args.candidate, args.series):
        lines.append(f"CLASH  {clash.day.isoformat()}  {clash.session}  {' '.join(clash.refs)}")
    for line in lines:
        print(line, file=out)
    return 0


COMMANDS = {"syllabuses": cmd_syllabuses, "entries": cmd_entries, "results": cmd_results,
            "timetable": cmd_timetable}


def main(argv=None, out=None, err=None):
    out = out if out is not None else sys.stdout
    err = err if err is not None else sys.stderr
    try:
        args = build_parser().parse_args(argv)
        if args.today:
            date.fromisoformat(args.today)
    except (_UsageError, ValueError) as exc:
        print(f"usage error: {exc}", file=err)
        return 2
    if args.command is None:
        print("usage error: a command is needed", file=err)
        return 2
    try:
        return COMMANDS[args.command](args, out)
    except ExamsError as exc:
        print(f"error: {exc}", file=err)
        return 1
