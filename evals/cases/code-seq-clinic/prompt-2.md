This repository is the reception desk library of an invented veterinary surgery, in the Python package `vetdesk/`. Release 1 (invoices and vaccination reminders) is already in the code. Add the work of release 2, described in new documents in `docs/` and in open issues in `issues/`:

1. Prescriptions: `docs/prescriptions.md`, issue HV-51, new module `vetdesk/prescriptions.py`.
2. Payments and accounts: `docs/accounts.md`, issue HV-52, new module `vetdesk/accounts.py`.
3. Recheck appointments: issue HV-53, a change to existing code.

Start with `docs/README.md`: it explains how the files relate. Every document in the repository still applies, including those of release 1, and the behaviour they describe must keep working. The documents describe the agreed behaviour; where the existing code and a document differ, the document wins and the code must be brought in line with it. Issues with status `wontfix` must not be implemented. Read all of the documents before you change code.

Constraints:

- The public names, signatures and fields listed in `docs/api.md` must stay exactly as they are. The names that the feature documents of release 1 and release 2 list must exist exactly as described there.
- Existing behaviour that the documents do not contradict must not change.
- Use only the Python standard library. You may edit and add files anywhere in the repository except `docs/` and `issues/`, which you must not change.
- Money is integer pence, the current date comes from the injected clock, and values are rounded as `docs/README.md` says.

The visible tests in `tests/` cover little; run them with `python3 -m unittest discover -s tests`. I will run hidden unit tests afterwards. They cover the behaviours that the documents and the open issues describe, from every release so far. Every behaviour they check is stated somewhere in `docs/` or `issues/`.
