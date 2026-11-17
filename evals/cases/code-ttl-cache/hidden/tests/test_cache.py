import unittest

from cache import TTLCache


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def make(capacity=3, ttl=10):
    clk = Clock()
    return TTLCache(capacity, ttl, clock=clk), clk


class CacheTests(unittest.TestCase):
    def test_basic_and_default(self):
        c, _ = make()
        c.put("a", 1)
        self.assertEqual(c.get("a"), 1)
        self.assertIsNone(c.get("zz"))
        self.assertEqual(c.get("zz", 5), 5)
        self.assertEqual(len(c), 1)

    def test_expired_do_not_count_toward_capacity(self):
        c, clk = make(capacity=2, ttl=100)
        c.put("a", 1, ttl=5)
        c.put("b", 2)
        c.get("a")           # b is now least recently used
        clk.t += 6           # a is dead, b is alive
        c.put("c", 3)        # must discard dead a, not evict live b
        self.assertEqual(c.get("b"), 2, "expired_counted_toward_capacity")
        self.assertEqual(c.get("c"), 3)
        self.assertEqual(len(c), 2)

    def test_len_and_contains_ignore_dead(self):
        c, clk = make(capacity=3, ttl=10)
        c.put("a", 1)
        c.put("b", 2)
        clk.t += 10          # exactly at expiry: dead
        self.assertEqual(len(c), 0, "len_counts_dead")
        self.assertNotIn("a", c, "expiry_boundary")
        self.assertEqual(c.keys(), [])

    def test_get_refreshes_recency_not_ttl(self):
        c, clk = make(capacity=2, ttl=10)
        c.put("a", 1)
        c.put("b", 2)
        c.get("a")
        c.put("c", 3)        # evicts b, the LRU
        self.assertEqual(c.keys(), ["a", "c"], "get_did_not_refresh_recency")
        clk.t += 9
        self.assertEqual(c.get("a"), 1)
        clk.t += 2           # 11s after put: dead despite the get at 9s
        self.assertIsNone(c.get("a"), "get_extended_ttl")

    def test_put_existing_resets_ttl_and_recency_without_eviction(self):
        c, clk = make(capacity=2, ttl=10)
        c.put("a", 1)
        c.put("b", 2)
        clk.t += 8
        c.put("a", 11)       # full, but updating: nothing evicted
        self.assertEqual(c.keys(), ["b", "a"], "update_evicted_or_misordered")
        c.put("a", 12)       # updating the newest key again: b must survive
        self.assertEqual(c.keys(), ["b", "a"], "update_evicted_other_key")
        c.put("b", 22)       # updating the most-recent-but-one key must not evict a
        self.assertEqual(c.keys(), ["a", "b"], "update_evicted_other_key")
        clk.t += 5           # a renewed at 8, b renewed at 8: both alive
        self.assertEqual(c.get("a"), 12)
        self.assertEqual(c.get("b"), 22)
        clk.t += 6           # 11s after the renewal: both dead
        self.assertEqual(len(c), 0, "update_did_not_reset_ttl")

    def test_contains_and_keys_do_not_change_recency(self):
        c, _ = make(capacity=2)
        c.put("a", 1)
        c.put("b", 2)
        self.assertIn("a", c)
        c.keys()
        c.put("c", 3)        # a is still LRU
        self.assertEqual(c.keys(), ["b", "c"], "contains_changed_recency")

    def test_eviction_order_mixed(self):
        c, _ = make(capacity=3)
        for k in "abc":
            c.put(k, k)
        c.get("a")
        c.put("b", "B")      # order: c a b
        self.assertEqual(c.keys(), ["c", "a", "b"])
        c.put("d", "d")      # evicts c
        self.assertEqual(c.keys(), ["a", "b", "d"], "eviction_order")
        c.get("a")
        c.put("e", "e")      # evicts b
        self.assertEqual(c.keys(), ["d", "a", "e"], "eviction_order_2")

    def test_per_entry_ttl(self):
        c, clk = make(ttl=10)
        c.put("short", 1, ttl=2)
        c.put("long", 2, ttl=50)
        c.put("dflt", 3)
        clk.t += 3
        self.assertEqual(c.keys(), ["long", "dflt"], "per_entry_ttl")
        clk.t += 8
        self.assertEqual(c.keys(), ["long"])

    def test_capacity_one(self):
        c, clk = make(capacity=1, ttl=10)
        c.put("a", 1)
        c.put("b", 2)
        self.assertIsNone(c.get("a"))
        self.assertEqual(c.get("b"), 2)
        c.put("b", 3)
        self.assertEqual(c.keys(), ["b"], "capacity_one")
        clk.t += 10
        c.put("c", 4)
        self.assertEqual(c.keys(), ["c"])
        self.assertEqual(len(c), 1)

    def test_none_value_is_a_hit(self):
        c, _ = make()
        c.put("a", None)
        self.assertEqual(c.get("a", "miss"), None, "none_value_treated_as_miss")
        self.assertIn("a", c)

    def test_bad_arguments(self):
        for args in ((0, 5), (-1, 5), (2, 0), (2, -3)):
            with self.assertRaises(ValueError, msg=f"bad_args {args}"):
                TTLCache(*args)


if __name__ == "__main__":
    unittest.main()
