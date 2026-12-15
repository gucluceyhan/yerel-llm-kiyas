# Görev: Süre aşımlı (TTL) LRU önbellek

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane):

```python
import time
from typing import Any, Callable, Hashable

class TTLCache:
    def __init__(self, capacity: int, default_ttl: float,
                 clock: Callable[[], float] = time.monotonic) -> None: ...
    def set(self, key: Hashable, value: Any, ttl: float | None = None) -> None: ...
    def get(self, key: Hashable, default: Any = None) -> Any: ...
    def delete(self, key: Hashable) -> bool: ...
    def __len__(self) -> int: ...
    def __contains__(self, key: Hashable) -> bool: ...
    def keys(self) -> list: ...
```

## Kurallar

- Zaman yalnızca `clock()` çağrılarak okunur (testler sahte bir saat verir).
- `capacity < 1` veya `default_ttl <= 0` → `ValueError`. `set` içinde verilen `ttl <= 0` → `ValueError`.
- Bir kayıt `set` anındaki `clock()` + `ttl` (verilmemişse `default_ttl`) zamanında **sona erer**; `clock() >= sona_erme` olduğu anda süresi dolmuştur ve hiçbir işlemde görünmez.
- **Yakın kullanım (recency):** `set` ve **başarılı** `get` kaydı en yeni kullanılan (MRU) yapar. `get` süreyi uzatmaz. `__contains__` ve `keys()` yakın kullanım sırasını **değiştirmez**.
- Var olan bir anahtara `set`: değer ve süre yenilenir, kayıt MRU olur.
- **Yer açma:** Yeni bir anahtar eklenirken (var olanı güncellemek değil) önbellek doluysa: önce süresi dolmuş **tüm** kayıtlar atılır; hâlâ `capacity` kadar canlı kayıt varsa en eski kullanılan (LRU) kayıt atılır. Yani süresi dolmuş kayıt varken canlı bir kayıt asla atılmaz.
- `get(key, default)`: canlı kayıt yoksa `default` döner.
- `delete(key)`: canlı bir kayıt silindiyse `True`, yoksa (veya süresi dolmuşsa) `False`.
- `len(cache)`: canlı kayıt sayısı. `keys()`: canlı anahtarlar, LRU'dan MRU'ya sırayla.
- Performans: `set`/`get`/`delete`/`len`/`in` amortize **O(log n)** veya daha iyi olmalı. Kapasitesi 50 000 olan bir önbellekte her işlemden sonra `len()` çağrılan 200 000 işlemlik bir iş yükü birkaç saniyede bitmelidir. (`keys()` O(n) olabilir.)

## Örnek

```python
t = [0.0]
c = TTLCache(2, 10, clock=lambda: t[0])
c.set("a", 1); c.set("b", 2, ttl=1)
t[0] = 1.0            # "b" süresi doldu
c.set("c", 3)         # yer açmak için "a" değil, süresi dolmuş "b" atılır
c.keys()              # ["a", "c"]
```
