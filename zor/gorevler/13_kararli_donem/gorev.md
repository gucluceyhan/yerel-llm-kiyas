# Görev: Kararlı dönemleri sayma

Bir ölçüm serisinde (ör. dakikalık gerilim değerleri), en büyük ve en küçük değeri arasındaki fark `k`'yı aşmayan **ardışık** dönemlere "kararlı dönem" diyoruz.

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane):

```python
def kararli_donemler(degerler: list[int], k: int, min_uzunluk: int = 1) -> tuple[int, int, int]: ...
```

Dönüş değeri `(sayi, en_uzun, baslangic)`:

- `sayi`: `max(degerler[i:j]) - min(degerler[i:j]) <= k` koşulunu sağlayan ve uzunluğu (`j - i`) **en az `min_uzunluk`** olan tüm boş olmayan ardışık dilimlerin sayısı (`0 <= i < j <= n`).
- `en_uzun`: koşulu sağlayan en uzun dilimin uzunluğu (`min_uzunluk`'tan **bağımsız**; tüm kararlı dilimler arasında).
- `baslangic`: bu uzunlukta birden çok dilim varsa **en küçük başlangıç indeksi**.

Kurallar:

- Boş liste → `(0, 0, -1)`.
- `k < 0` → `ValueError`. `min_uzunluk < 1` → `ValueError`.
- Değerler tam sayıdır (negatif olabilir).
- Performans: `n = 300 000` için birkaç saniyeden kısa sürmelidir; **tüm değerler eşit** gibi en kötü durumlar dahil. (Sonuç `sayi` çok büyük olabilir; Python int kullan.)

## Örnekler

```python
kararli_donemler([1, 3, 2, 6], 2)
# Kararlı dilimler: [1] [3] [2] [6] [1,3] [3,2] [1,3,2]  -> sayi = 7
# en uzun [1,3,2] (uzunluk 3, başlangıç 0)
# -> (7, 3, 0)

kararli_donemler([1, 3, 2, 6], 2, min_uzunluk=2)   # (3, 3, 0)
```
