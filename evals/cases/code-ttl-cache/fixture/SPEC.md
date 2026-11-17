# TTLCache

An in-memory cache that holds at most `capacity` live entries. When room is
needed, the least recently used live entry is evicted. Every entry also has a
time to live (TTL) after which it is dead.

## Construction

`TTLCache(capacity, ttl, clock=time.monotonic)`

- `capacity`: int, at least 1. Anything smaller raises `ValueError`.
- `ttl`: default lifetime in seconds, a number greater than 0. Anything else raises `ValueError`.
- `clock`: a zero-argument callable returning the current time in seconds. The
  cache never reads the real time except through this callable. Tests pass a fake.

## Expiry

An entry stored at time `t0` with lifetime `L` is dead when `clock() - t0 >= L`
(so it is already dead at exactly `t0 + L`). A dead entry behaves as if it was
never stored: it is not returned, not counted, not listed.

## Operations

- `put(key, value, ttl=None)`: store the value. `ttl` overrides the default
  lifetime for this entry only. The entry becomes the most recently used and its
  clock starts at the current time, also when the key already existed (the old
  value, lifetime and position are replaced). If the key is new and the cache
  already holds `capacity` live entries, first discard every dead entry, then if
  it is still full evict the least recently used entry. Updating an existing
  live key never evicts anything.
- `get(key, default=None)`: return the value of a live entry, else `default`.
  A hit makes the entry the most recently used. It does NOT extend the entry's
  lifetime; the expiry time stays what `put` set.
- `key in cache`: True only for a live entry. It does not change recency.
- `len(cache)`: the number of live entries.
- `cache.keys()`: a list of the live keys ordered from least recently used to
  most recently used. It does not change recency.

## Notes

Reading or testing for a dead entry may remove it, but nothing may rely on a
background thread. All the rules above must hold no matter which methods were
called before.
