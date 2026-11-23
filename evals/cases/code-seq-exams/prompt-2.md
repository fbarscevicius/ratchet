This repository is the examinations office library of an invented examinations board, in the Python package `exams/`. Release 1 (invoices for centres, the grade distribution and the fixes of release 1) is already in the code. Do the work of release 2, described in new and updated documents in `docs/` and in the open issues in `issues/`:

1. Enquiries about results: `docs/enquiries.md`, issue EX-201, new module `exams/enquiries.py`.
2. Moderation of coursework: `docs/moderation.md`, issue EX-202, new module `exams/moderation.py`.
3. The examination timetable, now documented in `docs/timetable.md`, and two new syllabuses (EX-207).
4. The other open issues in `issues/`, which change and fix existing code, including the modules of release 1.

Start with `docs/README.md`: it explains how the files relate. Every document in the repository still applies, including those of release 1, and the behaviour they describe must keep working. The documents describe the agreed behaviour; where the existing code and a document differ, the document wins and the code must be brought in line with it, whether or not an issue mentions the difference. Issues with status `wontfix` or `superseded` must not be implemented. Read all of the documents before you change code.

Constraints:

- The public names, signatures, argument names and fields listed in `docs/api.md` must stay exactly as they are listed there. The new names that the documents list must exist exactly as described.
- Existing behaviour that the documents do not contradict must not change.
- Use only the Python standard library. You may edit and add files anywhere in the repository except `docs/` and `issues/`, which you must not change.
- Money is integer pence, the current date comes from the injected clock, and values are rounded as `docs/README.md` says.

The visible tests in `tests/` cover little; run them with `python3 -m unittest discover -s tests`. I will run hidden unit tests afterwards. They cover the behaviours that the documents and the open issues describe, from every release so far. Every behaviour they check is stated somewhere in `docs/` or `issues/`.
