import heapq
import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, capacity, default_ttl, clock=time.monotonic):
        if capacity < 1 or default_ttl <= 0:
            raise ValueError("geçersiz parametre")
        self._cap = capacity
        self._ttl = default_ttl
        self._clock = clock
        self._d = OrderedDict()  # key -> (value, expires, gen)
        self._heap = []  # (expires, gen, key)
        self._gen = 0

    def _purge(self, now):
        h = self._heap
        while h and h[0][0] <= now:
            exp, gen, key = heapq.heappop(h)
            e = self._d.get(key)
            if e is not None and e[2] == gen:
                del self._d[key]
        if len(h) > 2 * len(self._d) + 64:
            self._heap = [(e[1], e[2], k) for k, e in self._d.items()]
            heapq.heapify(self._heap)

    def set(self, key, value, ttl=None):
        if ttl is None:
            ttl = self._ttl
        if ttl <= 0:
            raise ValueError("ttl pozitif olmalı")
        now = self._clock()
        self._purge(now)
        if key not in self._d and len(self._d) >= self._cap:
            self._d.popitem(last=False)
        self._gen += 1
        exp = now + ttl
        self._d[key] = (value, exp, self._gen)
        self._d.move_to_end(key)
        heapq.heappush(self._heap, (exp, self._gen, key))

    def get(self, key, default=None):
        self._purge(self._clock())
        e = self._d.get(key)
        if e is None:
            return default
        self._d.move_to_end(key)
        return e[0]

    def delete(self, key):
        self._purge(self._clock())
        return self._d.pop(key, None) is not None

    def __len__(self):
        self._purge(self._clock())
        return len(self._d)

    def __contains__(self, key):
        self._purge(self._clock())
        return key in self._d

    def keys(self):
        self._purge(self._clock())
        return list(self._d)
