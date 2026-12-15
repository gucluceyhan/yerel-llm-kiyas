# Görev: Zaman serisinde eşik aşımı dönemleri

Bir sensörden (ör. trafo sıcaklığı veya anlık güç) gelen örneklerle çalışıyoruz. `cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane):

```python
import math

def esik_asimlari(ornekler: list[tuple[float, float]], esik: float,
                  en_kisa: float = 0.0, azami_bosluk: float = math.inf) -> list[tuple[float, float]]: ...

def enerji(ornekler: list[tuple[float, float]], azami_bosluk: float = math.inf) -> float: ...
```

Her örnek `(t, deger)` çiftidir (`t` saniye cinsinden zaman).

## Ön işleme (iki fonksiyon için de)

1. `deger`'i NaN olan örnekler **hiç yokmuş gibi** atılır.
2. Aynı `t`'ye sahip birden çok örnek varsa **girdide en son gelen** geçerlidir.
3. Örnekler herhangi bir sırada gelebilir; zamana göre sıralanarak işlenir.

## Sinyal modeli

- Zamanca ardışık iki örnek arasındaki fark `<= azami_bosluk` ise bu iki örnek **bağlıdır** ve aradaki sinyal iki değer arasında **doğrusal** kabul edilir.
- Fark `> azami_bosluk` ise arada veri yoktur (sinyal tanımsız); hiçbir dönem bu boşluğu kapsayamaz.

## `esik_asimlari`

Sinyalin **kesinlikle** `esik`'ten büyük olduğu, kesintisiz (boşluk içermeyen) en geniş zaman aralıklarını `(baslangic, bitis)` listesi olarak, başlangıca göre sıralı döndürür.

- **Başlangıç:** Eşiğin üstündeki bir örnek, kendisinden önceki **bağlı** örnek eşiğin üstünde değilse (`<= esik`), dönem iki örnek arasındaki doğrunun `esik` değerini kestiği anda başlar. Önceki örnek yoksa veya bağlı değilse dönem eşik üstü örneğin kendi zamanında başlar.
- **Bitiş:** Simetrik olarak; eşik üstü bir örnekten sonraki **bağlı** örnek eşik üstünde değilse dönem kesişim anında biter. Sonraki örnek yoksa veya bağlı değilse dönem eşik üstü son örneğin zamanında biter.
- Değeri tam `esik`'e eşit olan bir örnek eşik üstü **sayılmaz**; iki eşik üstü örnek arasında böyle bir örnek varsa iki ayrı dönem oluşur (biri o anda biter, diğeri o anda başlar).
- Her iki yanı bağlantısız tek bir eşik üstü örnek, sıfır uzunlukta `(t, t)` dönem üretir.
- Süresi (`bitis - baslangic`) `en_kisa`'dan küçük olan dönemler atılır.
- `en_kisa < 0` veya `azami_bosluk <= 0` → `ValueError`.

## `enerji`

Sinyalin zamana göre integrali (trapez kuralı): yalnızca **bağlı** ardışık örnek çiftleri için `(t2 - t1) * (d1 + d2) / 2` toplanır. Hiç bağlı çift yoksa `0.0`. `azami_bosluk <= 0` → `ValueError`.

## Örnekler

```python
esik_asimlari([(0, 0), (10, 20), (20, 0)], esik=10)          # [(5.0, 15.0)]
esik_asimlari([(0, 20), (10, 20), (100, 20), (110, 0)], 10, azami_bosluk=30)
# [(0, 10), (100, 105.0)]
enerji([(0, 0), (10, 20), (20, 0)])                           # 200.0
```
