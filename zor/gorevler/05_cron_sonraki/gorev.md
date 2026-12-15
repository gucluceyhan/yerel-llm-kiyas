# Görev: Cron ifadesinden sonraki çalışma zamanlarını bulma

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane):

```python
from datetime import datetime

def sonraki_calismalar(ifade: str, baslangic: datetime, adet: int) -> list[datetime]: ...
```

`baslangic` anından **kesinlikle sonra** gelen ilk `adet` çalışma zamanını artan sırada döndürür. Tüm zamanlar saat dilimsiz (naive) `datetime`'dır; saniye ve mikrosaniyesi `0` olmalıdır.

## İfade sözdizimi

Boşluklarla (bir veya daha fazla, baş/son boşluk serbest) ayrılmış **tam 5 alan**: `dakika saat ay_günü ay hafta_günü`.

| Alan | Aralık | Adlar (büyük/küçük harf duyarsız) |
|---|---|---|
| dakika | 0–59 | — |
| saat | 0–23 | — |
| ay günü | 1–31 | — |
| ay | 1–12 | `JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC` |
| hafta günü | 0–7 (0 ve 7 = Pazar) | `SUN MON TUE WED THU FRI SAT` (SUN=0) |

Her alan virgülle ayrılmış bir veya daha fazla öğeden oluşur. Öğe biçimleri:

- `*` — alanın tamamı
- `*/s` — alanın en küçük değerinden başlayıp `s` adımla
- `a` — tek değer
- `a-b` — `a`'dan `b`'ye dahil (`a <= b` olmalı; sarmalama yok)
- `a-b/s` — aralıkta `s` adımla (`a`, `a+s`, … `<= b`)
- `a/s` — `a`'dan alanın en büyük değerine kadar `s` adımla

`a` ve `b` sayı veya (izin verilen alanlarda) ad olabilir; `s` pozitif bir tam sayıdır. Hafta gününde `7`, `0` (Pazar) ile aynıdır; `5-7` geçerlidir (Cuma, Cumartesi, Pazar).

Geçersiz her şey `ValueError` verir: alan sayısı ≠ 5, aralık dışı değer, `a > b`, adım 0, boş öğe (`1,,2`), tanınmayan ad, bozuk sözdizimi.

## Eşleşme kuralı

Bir dakika; dakika, saat ve ay alanlarıyla eşleşmeli, ayrıca gün koşulu sağlanmalıdır:

- Ay günü alanı **veya** hafta günü alanı `*` karakteriyle **başlıyorsa** (ör. `*`, `*/2`): gün, iki alanın **ikisiyle birden** eşleşmelidir.
- İkisi de `*` ile başlamıyorsa: gün, iki alandan **herhangi biriyle** eşleşmesi yeterlidir (klasik cron davranışı). Ör. `0 0 13 * FRI` → her ayın 13'ü **ve** her Cuma.

## Diğer kurallar

- `adet == 0` → `[]`; `adet < 0` → `ValueError`.
- `baslangic` saat dilimi bilgisi içeriyorsa → `ValueError`.
- Aramaya başlanan her noktadan (ilk arama için `baslangic`, sonrakiler için bir önceki sonuç) itibaren **3000 gün** içinde eşleşme yoksa `ValueError` (ör. `0 0 30 2 *` hiç gerçekleşmez).
- Performans: Çalışmalar arasında yıllar olan ifadeler için bile (ör. `0 0 29 2 *` ile 20 sonuç) hızlı olmalıdır; dakika dakika ilerleyen bir arama yeterli DEĞİLDİR.

## Örnekler

```python
sonraki_calismalar("*/15 * * * *", datetime(2026, 1, 1, 10, 7, 30), 3)
# [10:15, 10:30, 10:45]  (2026-01-01)

sonraki_calismalar("0 0 13 * FRI", datetime(2026, 1, 1), 3)
# [2026-01-02 00:00, 2026-01-09 00:00, 2026-01-13 00:00]
```
