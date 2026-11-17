`ledger.split.split(total_cents, weights)` in this repo loses cents: it truncates each share, so the shares often add up to less than the total. Fix it. Only edit files under `ledger/`; keep `ledger.split`, `ledger.format_cents` and `ledger.parse_cents` importable as they are today.

Required behaviour:

- `total_cents` is an int (positive, negative or zero, possibly very large, up to about 10**18). `weights` is a sequence of non-negative ints. Return a list of ints, one per weight, in the same order. Use exact integer arithmetic only, no floats. Do not modify the `weights` argument.
- The shares must always add up to exactly `total_cents`.
- Use the largest remainder method. Each share starts as the floor of its exact proportional amount. The cents still unassigned are then handed out one each, to the shares with the largest fractional remainder. If remainders are equal, the earlier weight (lower index) wins.
- A weight of 0 always gets a share of 0.
- A negative total mirrors the positive case: split the absolute value, then negate every share. For example `split(-100, [1, 1, 1])` is `[-34, -33, -33]`.
- A single weight gets the whole total.
- If `weights` is empty, contains a negative number, or sums to 0, raise `ValueError`.

Tests I will run afterwards cover the behaviours described here, including large and randomly generated inputs.
