This repository is an entries and results library for an invented running league, in the Python package `raceday/`. It already handles clubs, runners, races, entries, finish times, age categories and the result list. Add the six features of this release, each described in its own document in `docs/` and in one open issue in `issues/`:

1. Age grading: `docs/age-grading.md`, issue RD-41, new module `raceday/agegrade.py`.
2. Club team scoring: `docs/teams.md`, issue RD-42, new module `raceday/teams.py`.
3. Series standings: `docs/series.md`, issue RD-43, new module `raceday/series.py`.
4. Entry fees and takings: `docs/fees.md`, issue RD-44, new module `raceday/fees.py`.
5. Bib allocation: `docs/bibs.md`, issue RD-45, new module `raceday/bibs.py`.
6. CSV export: `docs/export.md`, issue RD-46, new module `raceday/export.py`.

The two rules in `docs/shared-rules.md` apply to all six features. Start with `docs/README.md`: it explains how the files relate. The documents describe the agreed behaviour; where the existing code and a document differ, the document wins and the code must be brought in line with it. Issues with status `wontfix` must not be implemented. Read all of the documents before you change code.

Constraints:

- The public names, signatures and fields listed in `docs/api.md` must stay exactly as they are. The new names that the feature documents list must exist exactly as described there.
- Existing behaviour that the documents do not contradict must not change.
- Use only the Python standard library. Edit and add files under `raceday/` and, if you want, add tests under `tests/`. Do not edit `docs/` or `issues/`.
- Money is integer pence, times are whole seconds, the current date comes from the injected clock, and values are rounded as `docs/README.md` says.

The visible tests in `tests/` cover little; run them with `python3 -m unittest discover -s tests`. I will run hidden unit tests afterwards. They cover the behaviours that the documents and the open issues describe, including the shared rules. Every behaviour they check is stated somewhere in `docs/` or `issues/`.
