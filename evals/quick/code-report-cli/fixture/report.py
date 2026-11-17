"""Sum the numeric columns of a CSV file.

usage: python3 report.py FILE
"""
import sys


def is_int(text):
    try:
        int(text)
        return True
    except ValueError:
        return False


def main(argv):
    with open(argv[1]) as f:
        lines = f.read().splitlines()
    if not lines:
        return 0
    header = lines[0].split(",")
    rows = [line.split(",") for line in lines[1:]]
    for i, name in enumerate(header):
        values = [r[i] for r in rows if i < len(r)]
        if all(v == "" or is_int(v) for v in values):
            print(f"{name}: {sum(int(v) for v in values if v != '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
