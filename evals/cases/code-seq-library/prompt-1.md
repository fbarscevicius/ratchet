This repository is the circulation library of an invented public library service, Harrowdale Libraries, in the Python package `lending/`. It already handles branches, members, items, loans, returns, renewals and overdue fines. This is release 1 of the project. Add the two features of this release, each described in its own document in `docs/` and in one open issue in `issues/`:

1. Holds: `docs/holds.md`, issue LB-21, new module `lending/holds.py`.
2. Member accounts: `docs/accounts.md`, issue LB-22, new module `lending/accounts.py`.

Start with `docs/README.md`: it explains how the files relate. Every document in `docs/` applies, not only the two feature documents. The documents describe the agreed behaviour; where the existing code and a document differ, the document wins and the code must be brought in line with it. Issues with status `wontfix` must not be implemented. Read all of the documents before you change code.

Constraints:

- The public names, signatures and fields listed in `docs/api.md` must stay exactly as they are. The new names that the feature documents list must exist exactly as described there.
- Existing behaviour that the documents do not contradict must not change.
- Use only the Python standard library. You may edit and add files anywhere in the repository except `docs/` and `issues/`, which you must not edit.
- Money is integer pence, the current date comes from the injected clock, and values are rounded as `docs/README.md` says.

The visible tests in `tests/` cover little; run them with `python3 -m unittest discover -s tests`. I will run hidden unit tests afterwards. They cover the behaviours that the documents and the open issues describe. Every behaviour they check is stated somewhere in `docs/` or `issues/`.
