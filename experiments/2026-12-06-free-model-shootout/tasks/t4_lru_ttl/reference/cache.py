import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, capacity, ttl, clock=time.monotonic):
        if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 1:
            raise ValueError("capacity must be an int >= 1")
        if not ttl > 0:
            raise ValueError("ttl must be > 0")
        self._cap = capacity
        self._ttl = ttl
        self._clock = clock
        self._d = OrderedDict()  # key -> (value, inserted_at)

    def _expired(self, inserted, now):
        return now - inserted >= self._ttl

    def _purge(self, now):
        for k in [k for k, (_, t) in self._d.items() if self._expired(t, now)]:
            del self._d[k]

    def get(self, key, default=None):
        now = self._clock()
        if key not in self._d:
            return default
        value, t = self._d[key]
        if self._expired(t, now):
            del self._d[key]
            return default
        self._d.move_to_end(key)
        return value

    def put(self, key, value):
        now = self._clock()
        if key in self._d:
            self._d[key] = (value, now)
            self._d.move_to_end(key)
            return
        if len(self._d) >= self._cap:
            self._purge(now)
            if len(self._d) >= self._cap:
                self._d.popitem(last=False)
        self._d[key] = (value, now)

    def __len__(self):
        now = self._clock()
        return sum(1 for _, t in self._d.values() if not self._expired(t, now))

    def __contains__(self, key):
        if key not in self._d:
            return False
        return not self._expired(self._d[key][1], self._clock())
