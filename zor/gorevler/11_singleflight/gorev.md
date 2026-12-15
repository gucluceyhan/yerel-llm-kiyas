# Görev: Eşzamanlı istekleri birleştiren "tek uçuş" yardımcısı (asyncio)

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane):

```python
from typing import Any, Awaitable, Callable, Hashable

class TekUcus:
    def __init__(self) -> None: ...
    async def yap(self, anahtar: Hashable, fabrika: Callable[[], Awaitable[Any]]) -> Any: ...
    def suruyor_mu(self, anahtar: Hashable) -> bool: ...
```

Amaç: Aynı anahtar için aynı anda gelen çağrılar tek bir pahalı işi paylaşsın (ör. aynı veriyi aynı anda isteyen 100 istemci için tek veritabanı sorgusu).

## Kurallar

1. `yap(anahtar, fabrika)` çağrıldığında o anahtar için **süren bir iş yoksa** `fabrika()` çağrılır ve dönen awaitable yeni "uçuş" olarak başlatılır. Süren bir iş varsa `fabrika` **çağrılmaz**; çağıran mevcut işin sonucunu bekler.
2. İş bir değer döndürürse o anda bekleyen **tüm** çağıranlar aynı değeri alır. İş bir istisna fırlatırsa bekleyen tüm çağıranlara **aynı istisna nesnesi** fırlatılır.
3. İş bittiğinde (başarı veya hata) anahtar serbest kalır: sonuç **önbelleğe alınmaz**, bir sonraki `yap` çağrısı işi yeniden başlatır. İş bittiği anda `suruyor_mu(anahtar)` `False` olmalıdır.
4. **Bekleyen iptali:** Bekleyenlerden birinin görevi iptal edilirse (ilk çağıran dahil!) yalnız o çağırana `CancelledError` fırlatılır; iş diğer bekleyenler için **çalışmaya devam eder**.
5. **Herkes iptal olursa:** Bir işi bekleyen çağıranların **hepsi** iptal edilmişse iş de iptal edilir (iş `CancelledError` alır) ve anahtar **hemen** serbest kalır: `suruyor_mu` `False` döner ve yeni bir `yap` çağrısı, eski işin temizliğinin bitmesini beklemeden yeni bir iş başlatır.
6. `fabrika()` çağrısının kendisi bir istisna fırlatırsa bu istisna doğrudan çağırana iletilir ve anahtar serbest kalır.
7. Farklı anahtarlar birbirinden tamamen bağımsızdır ve paralel çalışır.
8. `suruyor_mu(anahtar)`: o anahtar için başlatılmış ve henüz bitmemiş (ve 5. madde gereği bırakılmamış) bir iş varsa `True`.

## Örnek

```python
tu = TekUcus()
sayac = 0
async def sorgu():
    global sayac
    sayac += 1
    await asyncio.sleep(0.05)
    return "veri"

async def ana():
    return await asyncio.gather(*[tu.yap("k", sorgu) for _ in range(10)])

asyncio.run(ana())   # ["veri"] * 10, ve sayac == 1
```
