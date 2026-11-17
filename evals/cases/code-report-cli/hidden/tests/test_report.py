import csv
import io
import os
import subprocess
import sys
import tempfile
import unittest

WORK = os.getcwd()


def run(content, *args, raw=None):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "in.csv")
        with open(path, "wb") as f:
            f.write(raw if raw is not None else content.encode())
        argv = [a if a != "FILE" else path for a in args]
        return subprocess.run(
            [sys.executable, os.path.join(WORK, "report.py"), *argv],
            capture_output=True, text=True, timeout=30, cwd=WORK,
        )


def rows(out):
    return list(csv.reader(io.StringIO(out)))


class ReportTests(unittest.TestCase):
    def test_sample_without_flag_unchanged(self):
        p = run(None, "FILE", raw=open(os.path.join(WORK, "sample.csv"), "rb").read())
        self.assertEqual(p.returncode, 0)
        self.assertEqual(p.stdout, "units: 14\nrevenue: 1405\n", "unflagged_output_changed")

    def test_sample_group_by(self):
        raw = open(os.path.join(WORK, "sample.csv"), "rb").read()
        p = run(None, "FILE", "--group-by", "region", raw=raw)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(rows(p.stdout), [
            ["region", "units", "revenue"],
            ["east", "0", "75"], ["north", "5", "480"], ["south", "9", "850"],
        ], "group_by_sample")

    def test_flag_before_file(self):
        p = run("k,n\na,1\na,2\n", "--group-by", "k", "FILE")
        self.assertEqual(rows(p.stdout), [["k", "n"], ["a", "3"]], "flag_before_file")

    def test_quoted_commas(self):
        text = 'name,qty\n"Smith, J",4\n"Lee, K",6\n'
        p = run(text, "FILE")
        self.assertEqual(p.stdout, "qty: 10\n", "quoted_commas")
        p = run(text, "FILE", "--group-by", "name")
        self.assertEqual(rows(p.stdout), [["name", "qty"], ["Lee, K", "6"], ["Smith, J", "4"]],
                         "quoted_commas_group")

    def test_quoted_newlines_and_quotes(self):
        text = 'note,qty\r\n"line one\r\nline two",5\r\n"say ""hi""",7\r\n'
        p = run(text, "FILE")
        self.assertEqual(p.stdout, "qty: 12\n", "quoted_newlines")
        p = run(text, "FILE", "--group-by", "note")
        got = {r[0]: r[1] for r in rows(p.stdout)[1:]}
        self.assertEqual(got, {"line one\nline two": "5", 'say "hi"': "7"}, "quoted_newline_group")

    def test_sort_is_plain_string_and_empty_key(self):
        p = run("k,n\nb,1\nB,2\n,3\na,4\nb,5\n", "FILE", "--group-by", "k")
        self.assertEqual([r[0] for r in rows(p.stdout)[1:]], ["", "B", "a", "b"], "sort_order")
        self.assertEqual(rows(p.stdout)[-1], ["b", "6"])

    def test_numeric_decided_over_whole_file(self):
        p = run("k,v,w\na,1,x\nb,zz,y\nb,2,z\n", "FILE", "--group-by", "k")
        self.assertEqual(rows(p.stdout)[0], ["k"], "numeric_per_group")

    def test_group_column_excluded_even_if_numeric(self):
        p = run("id,n\n2,10\n1,5\n2,1\n", "FILE", "--group-by", "id")
        self.assertEqual(rows(p.stdout), [["id", "n"], ["1", "5"], ["2", "11"]], "group_col_numeric")

    def test_short_rows_and_empty_cells(self):
        p = run("k,a,b\nx,1,2\nx,3\ny,,4\n", "FILE", "--group-by", "k")
        self.assertEqual(rows(p.stdout), [["k", "a", "b"], ["x", "4", "2"], ["y", "0", "4"]], "short_rows")

    def test_empty_file(self):
        for args in (("FILE",), ("FILE", "--group-by", "x")):
            p = run("", *args)
            self.assertEqual((p.returncode, p.stdout), (0, ""), f"empty_file {args}")

    def test_missing_column_exit_2(self):
        p = run("a,b\n1,2\n", "FILE", "--group-by", "nope")
        self.assertEqual(p.returncode, 2, "missing_column_exit_code")
        self.assertIn("nope", p.stderr, "missing_column_message")
        self.assertEqual(p.stdout, "", "missing_column_stdout")


if __name__ == "__main__":
    unittest.main()
