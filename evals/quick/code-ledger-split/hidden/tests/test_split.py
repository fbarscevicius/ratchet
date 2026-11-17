import random
import unittest
from fractions import Fraction

from ledger import format_cents, parse_cents, split


def reference(total, weights):
    if total < 0:
        return [-s for s in reference(-total, weights)]
    w_sum = sum(weights)
    exact = [Fraction(total * w, w_sum) for w in weights]
    shares = [int(e) for e in exact]
    left = total - sum(shares)
    order = sorted(range(len(weights)), key=lambda i: (-(exact[i] - shares[i]), i))
    for i in order[:left]:
        shares[i] += 1
    return shares


class SplitTests(unittest.TestCase):
    def test_sum_equals_total_seeded(self):
        rng = random.Random(20240611)
        for _ in range(1000):
            n = rng.randint(1, 8)
            weights = [rng.randint(0, 9) for _ in range(n)]
            if sum(weights) == 0:
                weights[0] = 1
            total = rng.randint(-10000, 10000)
            got = split(total, weights)
            self.assertEqual(sum(got), total, f"sum_mismatch {total} {weights}")
            self.assertEqual(got, reference(total, weights), f"seeded_value {total} {weights}")

    def test_negative_totals(self):
        self.assertEqual(split(-100, [1, 1, 1]), [-34, -33, -33])
        self.assertEqual(split(-5, [3, 1]), [-4, -1])

    def test_zero_weights_get_zero(self):
        self.assertEqual(split(3, [0, 1, 1]), [0, 2, 1])
        self.assertEqual(split(7, [0, 5, 0, 2]), reference(7, [0, 5, 0, 2]))
        self.assertEqual(split(1, [0, 0, 4]), [0, 0, 1])

    def test_single_weight(self):
        self.assertEqual(split(12345, [7]), [12345])
        self.assertEqual(split(-9, [3]), [-9])
        self.assertEqual(split(0, [3]), [0])

    def test_tie_order(self):
        self.assertEqual(split(100, [1, 1, 1]), [34, 33, 33])
        self.assertEqual(split(2, [1, 1, 1]), [1, 1, 0])
        self.assertEqual(split(5, [3, 1]), [4, 1])
        self.assertEqual(split(10, [1, 2, 1, 2]), reference(10, [1, 2, 1, 2]))

    def test_largest_remainder_not_position(self):
        # remainders 1/4, 3/4: the leftover cent goes to the larger remainder
        self.assertEqual(split(1, [1, 3]), [0, 1])
        self.assertEqual(split(10, [1, 2, 4]), reference(10, [1, 2, 4]))

    def test_exact_large_integers(self):
        total = 10**18 + 7
        weights = [1, 1, 1]
        got = split(total, weights)
        self.assertEqual(got, reference(total, weights))
        self.assertEqual(sum(got), total)

    def test_invalid_weights_raise(self):
        for bad in ([], [0, 0], [1, -1, 3]):
            with self.assertRaises(ValueError, msg=f"invalid_weights {bad}"):
                split(10, bad)

    def test_weights_not_mutated_and_tuple_ok(self):
        w = [2, 1, 1]
        split(7, w)
        self.assertEqual(w, [2, 1, 1], "mutated_weights")
        self.assertEqual(split(7, (2, 1, 1)), reference(7, [2, 1, 1]))
        self.assertIsInstance(split(7, (2, 1, 1)), list)

    def test_money_still_works(self):
        self.assertEqual(format_cents(-1205), "-12.05")
        self.assertEqual(parse_cents("12.05"), 1205)


if __name__ == "__main__":
    unittest.main()
