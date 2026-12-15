# Görev: Hatalı kayan pencere sınıfını düzelt

Bir sensör akışında son `pencere` saniyedeki ortalama/maksimum/minimum değerleri tutan bir sınıf yazılmış, ancak kullanıcılar hatalar bildiriyor. Aşağıdaki **hatalı** kodu incele ve **düzeltilmiş tam dosyayı** `cozum.py` olarak yaz (Python 3.11+, yalnız standart kütüphane). Sınıf adı, metot adları ve imzaları aynı kalmalıdır.

## Beklenen (doğru) davranış

```python
class KayanPencere:
    def __init__(self, pencere: float) -> None: ...
    def ekle(self, t: float, deger: float) -> None: ...
    def ilerlet(self, t: float) -> None: ...
    def adet(self) -> int: ...
    def ortalama(self) -> float | None: ...
    def maksimum(self) -> float | None: ...
    def minimum(self) -> float | None: ...
```

- `pencere <= 0` → `ValueError`.
- "Şimdi", `ekle` veya `ilerlet` ile görülen son zamandır. Pencere **`(şimdi - pencere, şimdi]`** aralığıdır: zamanı tam `şimdi - pencere` olan örnek pencerenin **dışındadır**.
- `ekle(t, deger)`: `t` zamanında bir örnek ekler ve şimdiyi `t` yapar. `ilerlet(t)`: örnek eklemeden şimdiyi `t` yapar (pencereden düşen örnekler artık hiçbir sonuca katılmaz).
- Zaman geri gidemez: `t`, görülen son zamandan küçükse (`ekle` veya `ilerlet` fark etmez) `ValueError`. Eşit zaman serbesttir (aynı anda birden çok örnek olabilir).
- `adet()`: penceredeki örnek sayısı. `ortalama()` / `maksimum()` / `minimum()`: penceredeki değerlerin ortalaması / en büyüğü / en küçüğü; pencere boşsa `None`. Ortalama, doğru değere `1e-9` göreli tolerans içinde eşit olmalıdır.
- Performans: Tüm işlemler **amortize O(1)** olmalıdır. Penceresinde 100 000'e kadar örnek bulunan 300 000 `ekle` + her adımda sorgu iş yükü birkaç saniyede bitmelidir.

## Bildirilen belirtiler

1. Zaman damgası tam olarak `şimdi - pencere` olan örnek hâlâ sayılıyor.
2. Aynı değer art arda iki kez gelip bunlardan eskisi pencereden düşünce `maksimum()` bazen gerçek maksimumdan **küçük** bir değer döndürüyor.
3. `ilerlet()` çağrıldıktan sonra `maksimum()`, `minimum()` ve `ortalama()` pencereden çoktan çıkmış değerleri yansıtıyor.
4. Pencere boşken `ortalama()` ve `maksimum()` istisna fırlatıyor.
5. Geriye giden zaman damgaları sessizce kabul ediliyor; geçersiz `pencere` değeri de reddedilmiyor.

## Hatalı kod

```python
from collections import deque


class KayanPencere:
    def __init__(self, pencere):
        self.pencere = pencere
        self.ornekler = deque()   # (t, deger)
        self.maxq = deque()       # artmayan sırada değerler
        self.minq = deque()
        self.toplam = 0.0
        self.simdi = None

    def _temizle(self):
        sinir = self.simdi - self.pencere
        while self.ornekler and self.ornekler[0][0] < sinir:
            t, v = self.ornekler.popleft()
            self.toplam -= v
            if self.maxq and self.maxq[0] == v:
                self.maxq.popleft()
            if self.minq and self.minq[0] == v:
                self.minq.popleft()

    def ekle(self, t, deger):
        self.simdi = t
        self.ornekler.append((t, deger))
        self.toplam += deger
        while self.maxq and self.maxq[-1] <= deger:
            self.maxq.pop()
        self.maxq.append(deger)
        while self.minq and self.minq[-1] > deger:
            self.minq.pop()
        self.minq.append(deger)
        self._temizle()

    def ilerlet(self, t):
        self.simdi = t
        while self.ornekler and self.ornekler[0][0] <= t - self.pencere:
            self.ornekler.popleft()

    def adet(self):
        return len(self.ornekler)

    def ortalama(self):
        return self.toplam / len(self.ornekler)

    def maksimum(self):
        return self.maxq[0]

    def minimum(self):
        return self.minq[0]
```
