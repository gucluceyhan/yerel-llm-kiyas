import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, capacity, default_ttl, clock=time.monotonic):
        self.cap = capacity
        self.ttl = default_ttl
        self.clock = clock
        self.d = OrderedDict()

    def _alive(self, key):
        e = self.d.get(key)
        return e is not None and self.clock() < e[1]

    def set(self, key, value, ttl=None):
        ttl = ttl or self.ttl
        if key in self.d:
            del self.d[key]
        elif len(self.d) >= self.cap:
            self.d.popitem(last=False)
        self.d[key] = (value, self.clock() + ttl)

    def get(self, key, default=None):
        if self._alive(key):
            self.d.move_to_end(key)
            return self.d[key][0]
        return default

    def delete(self, key):
        return self.d.pop(key, None) is not None

    def __len__(self):
        return sum(1 for k in list(self.d) if self._alive(k))

    def __contains__(self, key):
        if self._alive(key):
            self.d.move_to_end(key)
            return True
        return False

    def keys(self):
        return [k for k in self.d if self._alive(k)]
