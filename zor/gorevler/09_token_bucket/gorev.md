# Görev: İki katmanlı token-bucket hız sınırlayıcı

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane):

```python
import time
from typing import Callable, Hashable

class HizSinirlayici:
    def __init__(self, oran: float, kapasite: float,
                 global_oran: float, global_kapasite: float,
                 saat: Callable[[], float] = time.monotonic) -> None: ...
    def izin(self, anahtar: Hashable, maliyet: float = 1.0) -> bool: ...
    def bekleme(self, anahtar: Hashable, maliyet: float = 1.0) -> float: ...
    def kalan(self, anahtar: Hashable) -> float: ...
```

Her **anahtar** (ör. istemci kimliği) için ayrı bir kova (`oran` jeton/sn, en fazla `kapasite` jeton) ve **tüm anahtarların paylaştığı** tek bir global kova (`global_oran`, `global_kapasite`) vardır.

## Kurallar

- Zaman yalnızca `saat()` çağrılarak okunur.
- Dört sayısal parametreden herhangi biri `<= 0` ise `ValueError`.
- Kovalar **dolu** başlar. Bir anahtarın kovası, o anahtar ilk kez görüldüğünde dolu olarak oluşturulur.
- Dolum süreklidir: bir kova en son güncellendiği zamandan bu yana geçen `dt` saniye için `min(kapasite, jeton + oran * dt)` olur.
- **Saat geri giderse** geçen süre 0 sayılır (jeton eklenmez, eksilmez) ve kovanın "son güncelleme" zamanı geriye alınmaz; saat daha sonra ilerlediğinde dolum, görülmüş en büyük zamandan itibaren hesaplanır.
- `izin(anahtar, maliyet)`: Hem anahtarın kovasında hem global kovada en az `maliyet` jeton varsa ikisinden de `maliyet` düşülür ve `True` döner. Kovalardan **biri bile yetmezse hiçbir kovadan jeton düşülmez** ve `False` döner.
- Kayan nokta hatalarına karşı karşılaştırmalarda `1e-9` tolerans kullanılır: `jeton >= maliyet - 1e-9` yeterli sayılır (düşümden sonra jeton 0'ın altına inmez, 0'a sabitlenir).
- `maliyet <= 0`, `maliyet > kapasite` veya `maliyet > global_kapasite` → `ValueError` (`izin` ve `bekleme` için).
- `bekleme(anahtar, maliyet)`: Başka istek gelmezse `izin(anahtar, maliyet)`'in `True` döneceği en erken ana kadar kalan saniye (şu an mümkünse `0.0`). İki kovanın da yeterli olması gerektiğinden, ikisinin bekleme süresinin büyüğüdür. Jeton tüketmez.
- `kalan(anahtar)`: anahtarın kovasındaki güncel jeton sayısı (dolum uygulanmış). Hiç görülmemiş anahtar için `kapasite`.
- Performans: 10 000 farklı anahtar üzerinde 200 000 çağrı birkaç saniyede bitmelidir.

## Örnek

```python
t = [0.0]
h = HizSinirlayici(oran=1, kapasite=2, global_oran=10, global_kapasite=3, saat=lambda: t[0])
h.izin("a"), h.izin("a"), h.izin("a")   # True, True, False   (a'nın kovası boş)
h.izin("b")                             # True  (global'de 1 jeton kalmıştı)
h.izin("b")                             # False (global boş; b'den jeton DÜŞÜLMEZ)
h.kalan("b")                            # 1.0
h.bekleme("b")                          # 0.1  (global kovanın 1 jeton dolması)
```
