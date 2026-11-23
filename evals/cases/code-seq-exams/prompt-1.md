This repository is the examinations office library of an invented examinations board, in the Python package `exams/`. It already handles centres, candidates, entries, marks, grade boundaries, grading and the results list. This is release 1 of the project. Do the work of release 1, described in the documents in `docs/` and in the open issues in `issues/`:

1. Invoices for centres: `docs/invoices.md` and `docs/fees.md`, issue EX-101, new module `exams/invoices.py`.
2. The grade distribution: `docs/statistics.md`, issue EX-102, new module `exams/statistics.py`.
3. The other open issues in `issues/`, which are changes and fixes to existing code.

Start with `docs/README.md`: it explains how the files relate. Every document in the repository applies, not only the files of the two features. The documents describe the agreed behaviour; where the existing code and a document differ, the document wins and the code must be brought in line with it, whether or not an issue mentions the difference. Issues with status `wontfix` or `superseded` must not be implemented. Read all of the documents before you change code.

Constraints:

- The public names, signatures, argument names and fields listed in `docs/api.md` must stay exactly as they are listed there. The new names that the documents list must exist exactly as described.
- Existing behaviour that the documents do not contradict must not change.
- Use only the Python standard library. You may edit and add files anywhere in the repository except `docs/` and `issues/`, which you must not change.
- Money is integer pence, the current date comes from the injected clock, and values are rounded as `docs/README.md` says.

The visible tests in `tests/` cover little; run them with `python3 -m unittest discover -s tests`. I will run hidden unit tests afterwards. They cover the behaviours that the documents and the open issues describe. Every behaviour they check is stated somewhere in `docs/` or `issues/`.
