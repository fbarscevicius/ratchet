This repository is a small booking service library for an invented venue-hire company, in the Python package `bookings/`. Bring the package in line with the product documents in `docs/` and with the open issues in `docs/issues/`.

Start with `docs/README.md`. It explains how the files relate: the decision log `docs/CHANGELOG.md` overrides the spec files wherever they differ and a later entry overrides an earlier one, an exception in one file applies on top of a rule in another, and issues marked `wontfix` or `superseded` must not be implemented. The spec files, the decision log and the issues together describe the behaviour. Read all of them before you change code.

Constraints:

- The public names and signatures listed in `docs/api.md` must stay exactly as they are. New names that the documents ask for (for example `NoticeTooShort` and `find_free_slots`) must exist as described there.
- Behaviour that no document or open issue mentions must not change.
- Use only the Python standard library. Edit files under `bookings/` and, if you want, add tests under `tests/`. Do not edit `docs/`.
- Money is integer minor units, time comes from the injected clock, and all percentages are rounded as `docs/README.md` says.

The visible tests in `tests/` cover little; run them with `python3 -m unittest discover -s tests`. I will run hidden unit tests afterwards. They cover the behaviours that the documents and the open issues describe, including the interactions between rules (for example a discount applied to a surcharged price, a cap on combined discounts, a cancellation fee that has to be rounded, and time-of-day and date rules at the venue's local offset). Every behaviour they check is stated somewhere in `docs/`.
