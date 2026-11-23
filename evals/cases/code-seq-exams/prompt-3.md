This repository is the examinations office library of an invented examinations board, in the Python package `exams/`. Releases 1 and 2 (invoices, the grade distribution, enquiries about results, moderation, the timetable, two new syllabuses and the fixes of both releases) are already in the code. Do the work of release 3, described in new and updated documents in `docs/` and in the open issues in `issues/`:

1. Special consideration: `docs/consideration.md`, issue EX-301, new module `exams/consideration.py`.
2. Certificates: `docs/certificates.md`, issue EX-302, new module `exams/certificates.py`.
3. Access arrangements and invigilation, now documented in `docs/access-arrangements.md` and `docs/invigilation.md`.
4. The other open issues in `issues/`, which change and fix existing code, including the modules of releases 1 and 2.

Start with `docs/README.md`: it explains how the files relate, including how release 3 treats the rules of earlier releases. Every document in the repository still applies, including those of releases 1 and 2, and the behaviour they describe must keep working. The documents describe the agreed behaviour; where the existing code and a document differ, the document wins and the code must be brought in line with it, whether or not an issue mentions the difference. Issues with status `wontfix` or `superseded` must not be implemented. Read all of the documents before you change code.

Constraints:

- The public names, signatures, argument names and fields listed in `docs/api.md` must stay exactly as they are listed there. The new names that the documents list must exist exactly as described.
- Existing behaviour that the documents do not contradict must not change.
- Use only the Python standard library. You may edit and add files anywhere in the repository except `docs/` and `issues/`, which you must not change.
- Money is integer pence, the current date comes from the injected clock, and values are rounded as `docs/README.md` says.

The visible tests in `tests/` cover little; run them with `python3 -m unittest discover -s tests`. I will run hidden unit tests afterwards. They cover the behaviours that the documents and the open issues describe, from every release so far. Every behaviour they check is stated somewhere in `docs/` or `issues/`.
