"""LRU cache with per-entry time to live. See SPEC.md."""
import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, capacity, ttl, clock=time.monotonic):
        if not isinstance(capacity, int) or capacity < 1:
            raise ValueError("capacity must be an int >= 1")
        if not ttl or ttl <= 0:
            raise ValueError("ttl must be > 0")
        self._capacity = capacity
        self._ttl = ttl
        self._clock = clock
        self._data = OrderedDict()  # key -> (value, expires_at), LRU first

    def _purge(self):
        now = self._clock()
        for k in [k for k, (_, exp) in self._data.items() if now >= exp]:
            del self._data[k]

    def put(self, key, value, ttl=None):
        life = self._ttl if ttl is None else ttl
        self._purge()
        if key in self._data:
            del self._data[key]
        elif len(self._data) >= self._capacity:
            self._data.popitem(last=False)
        self._data[key] = (value, self._clock() + life)

    def get(self, key, default=None):
        self._purge()
        if key not in self._data:
            return default
        self._data.move_to_end(key)
        return self._data[key][0]

    def __contains__(self, key):
        self._purge()
        return key in self._data

    def __len__(self):
        self._purge()
        return len(self._data)

    def keys(self):
        self._purge()
        return list(self._data)
