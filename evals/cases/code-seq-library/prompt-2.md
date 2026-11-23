This repository is the circulation library of an invented public library service, Harrowdale Libraries, in the Python package `lending/`. Release 1 (holds and member accounts) is already in the code. This is release 2. Add the two features of this release, each described in its own document in `docs/` and in one open issue in `issues/`:

1. Pickup branches for holds: `docs/pickup.md`, issue LB-31, changes to `lending/holds.py` and `Library.return_item`.
2. Lost items: `docs/lost-items.md`, issue LB-32, new module `lending/lost.py`.

Start with `docs/README.md`: it explains how the files relate. Every document in `docs/` still applies, including those of release 1 and of the code before it. The documents describe the agreed behaviour; where the existing code and a document differ, the document wins and the code must be brought in line with it. Issues with status `wontfix` must not be implemented. Read all of the documents before you change code.

Constraints:

- The public names, signatures and fields listed in `docs/api.md` and in the feature documents of earlier releases must stay exactly as they are, except where a document of this release adds to them. The new names that this release's documents list must exist exactly as described there.
- Existing behaviour that the documents do not contradict must not change.
- Use only the Python standard library. You may edit and add files anywhere in the repository except `docs/` and `issues/`, which you must not edit.
- Money is integer pence, the current date comes from the injected clock, and values are rounded as `docs/README.md` says.

The visible tests in `tests/` cover little; run them with `python3 -m unittest discover -s tests`. I will run hidden unit tests afterwards. They cover the behaviours that the documents and the open issues describe, for this release and the earlier ones. Every behaviour they check is stated somewhere in `docs/` or `issues/`.
