"""Sum the numeric columns of a CSV file.

usage: python3 report.py FILE [--group-by COLUMN]
"""
import csv
import sys


def is_int(text):
    try:
        int(text)
        return True
    except ValueError:
        return False


def main(argv):
    args = argv[1:]
    group = None
    if "--group-by" in args:
        i = args.index("--group-by")
        group = args[i + 1]
        del args[i:i + 2]
    with open(args[0], newline="") as f:
        data = list(csv.reader(f))
    if not data:
        return 0
    header, rows = data[0], data[1:]
    if group is not None and group not in header:
        print(f"report.py: no such column: {group}", file=sys.stderr)
        return 2

    def cell(row, i):
        return row[i] if i < len(row) else ""

    gi = header.index(group) if group is not None else None
    numeric = [
        i for i in range(len(header))
        if i != gi and all(cell(r, i) == "" or is_int(cell(r, i)) for r in rows)
    ]
    if group is None:
        for i in numeric:
            print(f"{header[i]}: {sum(int(cell(r, i) or 0) for r in rows)}")
        return 0
    sums = {}
    for r in rows:
        acc = sums.setdefault(cell(r, gi), [0] * len(numeric))
        for j, i in enumerate(numeric):
            acc[j] += int(cell(r, i) or 0)
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow([header[gi]] + [header[i] for i in numeric])
    for key in sorted(sums):
        out.writerow([key] + sums[key])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
