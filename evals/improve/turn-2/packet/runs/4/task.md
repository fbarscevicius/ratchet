This repository is a stock and order-fulfilment library for an invented wholesale distributor, in the Python package `depot/`. Bring the package in line with the documents in `docs/` and with the open issues in `issues/`.

Start with `docs/README.md`. It explains how the files relate: the decision log `docs/decisions.md` wins over the rule files wherever they differ, and between two decisions on the same rule the higher-numbered one wins; an exception in one file applies on top of a rule in another; issues with status `wontfix` or `superseded` must not be implemented. The rule files, the decision log and the issues together describe the behaviour. Read all of them before you change code.

Constraints:

- The public names, signatures and fields listed in `docs/api.md` must stay exactly as they are. New names and fields that the documents ask for (for example `OrderLine.backordered` and the order status `partial`) must exist as described there.
- Existing behaviour that the documents do not contradict must not change.
- Use only the Python standard library. Edit files under `depot/` and, if you want, add tests under `tests/`. Do not edit `docs/` or `issues/`.
- Money is integer cents, stock is counted in eaches, the current date comes from the injected clock, and amounts are rounded as `docs/README.md` says.

The visible tests in `tests/` cover little; run them with `python3 -m unittest discover -s tests`. I will run hidden unit tests afterwards. They cover the behaviours that the documents and the open issues describe, including the interactions between rules (for example a quantity break on a line ordered in inner packs, a small order charge on an export customer's order, and a credit for goods that were bought at a discount). Every behaviour they check is stated somewhere in `docs/` or `issues/`.
