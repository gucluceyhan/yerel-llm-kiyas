# Görev: Sınırlı paralellikle iş koşturucu (asyncio)

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane):

```python
from dataclasses import dataclass
from typing import Any, Awaitable, Callable

@dataclass
class Sonuc:
    durum: str                       # "tamam" | "hata" | "zaman_asimi" | "iptal"
    deger: Any = None
    hata: BaseException | None = None

async def sinirli_calistir(
    isler: list[Callable[[], Awaitable[Any]]],
    limit: int,
    is_zaman_asimi: float | None = None,
    toplam_zaman_asimi: float | None = None,
) -> list[Sonuc]: ...
```

`isler` listesinin her öğesi, çağrıldığında bir awaitable (genellikle coroutine) döndüren **argümansız bir fabrikadır**.

## Kurallar

1. **Sonuç sırası:** Dönen liste `isler` ile aynı uzunlukta ve aynı sıradadır (i. sonuç i. işe aittir).
2. **Paralellik:** Aynı anda en fazla `limit` iş çalışır. Bir iş bitince sıradaki hemen başlatılır (toplu "dalga" bekleme yok). İşler liste sırasıyla başlatılır.
3. **Tembel başlatma:** Bir işin fabrikası **ancak o iş başlatılırken** çağrılır. Hiç başlatılmayan işin fabrikası hiç çağrılmaz.
4. **Başarı:** `Sonuc("tamam", deger=<dönen değer>)`.
5. **Hata:** Fabrika çağrısı veya işin kendisi bir `Exception` fırlatırsa `Sonuc("hata", hata=<istisna nesnesi>)`; diğer işler etkilenmez. Fabrikası hata veren iş bir paralellik yuvası işgal etmez.
6. **İş zaman aşımı:** `is_zaman_asimi` verilmişse, her iş **kendi başlama anından** itibaren bu kadar saniyede bitmezse iptal edilir ve `Sonuc("zaman_asimi")` olur. İptal edilen işin `CancelledError`'ı gerçekten alması gerekir (arka planda çalışmaya devam etmemeli).
7. **Toplam zaman aşımı:** `toplam_zaman_asimi` verilmişse, fonksiyon çağrıldıktan bu kadar saniye sonra: o an çalışan işler iptal edilir ve sonuçları `Sonuc("iptal")` olur; henüz başlamamış işler hiç başlatılmaz ve `Sonuc("iptal")` olur; o ana kadar bitmiş işlerin sonuçları korunur. Fonksiyon dönmeden önce iptal edilen işlerin gerçekten sonlanmasını bekler. Tüm işler daha önce biterse fonksiyon beklemeden hemen döner.
8. **Dış iptal:** `sinirli_calistir`'i çalıştıran görev iptal edilirse, çalışmakta olan tüm işler iptal edilir, **sonlanmaları beklenir** ve ardından `asyncio.CancelledError` yeniden fırlatılır. Fonksiyon döndüğünde veya istisna fırlattığında geride çalışan görev kalmamalıdır.
9. `limit < 1` → `ValueError`. Verilen zaman aşımı değerleri `<= 0` ise `ValueError`.
10. Boş liste → `[]`.

## Örnek

```python
async def is_(n):
    await asyncio.sleep(0.01 * n)
    return n * n

sonuc = asyncio.run(sinirli_calistir([lambda n=n: is_(n) for n in range(5)], limit=2))
[s.deger for s in sonuc]   # [0, 1, 4, 9, 16]
```
