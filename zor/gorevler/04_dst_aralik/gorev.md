# Görev: Yerel saat aralıklarını DST geçişlerine dikkat ederek birleştirme

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane; saat dilimleri için `zoneinfo`):

```python
def birlestir(araliklar: list[tuple[str, str]], tz: str) -> list[tuple[str, str]]: ...
def toplam_sure(araliklar: list[tuple[str, str]], tz: str) -> int: ...
```

Her aralık `(baslangic, bitis)` biçiminde, `tz` saat diliminde (IANA adı, ör. `"Europe/Berlin"`) **yerel duvar saati** olarak verilir.

## Girdi

- Zaman metinleri `datetime.fromisoformat` ile okunabilen, **saat dilimi bilgisi içermeyen** ISO metinleridir: `"2026-03-29T01:30"` veya `"2026-03-29T01:30:15"`. Saat dilimi/ofset içeren (`"...+02:00"`, `"...Z"`) veya okunamayan metin → `ValueError`.
- Bilinmeyen saat dilimi adı → `ValueError` (başka bir istisna tipi değil).

## Yerel saatin yoruma kuralları

- **Olmayan yerel saat** (ilkbahar ileri alınmasında atlanan saatler, ör. Berlin'de 29 Mart 2026 02:30): o uca sahip aralık için `ValueError`.
- **İki kez yaşanan yerel saat** (sonbahar geri alınması, ör. Berlin'de 25 Ekim 2026 02:30): **başlangıç** ucu için ilk yaşanış (yaz saati), **bitiş** ucu için ikinci yaşanış (kış saati) kullanılır. Böylece aralık olabilecek en geniş hâliyle yorumlanır.
- İki kez yaşanmayan saatler için bu kural etkisizdir.

## İşlem

1. Her aralık yukarıdaki kurallarla UTC'ye çevrilir.
2. UTC'de bitiş < başlangıç ise `ValueError`. (Not: yerel saat olarak "geri gidiyor" gibi görünen bir aralık, UTC'de geçerli olabilir!) Bitiş == başlangıç olan (boş) aralıklar atılır.
3. Kalan aralıklar UTC'de sıralanır; **örtüşen veya uç uca değen** (birinin bitişi diğerinin başlangıcına eşit) aralıklar birleştirilir.

## Çıktı

- `birlestir`: Başlangıca göre sıralı, birbirine değmeyen aralıklar listesi; her uç `"YYYY-MM-DDTHH:MM:SSZ"` biçiminde UTC metni.
- `toplam_sure`: Birleştirilmiş aralıkların toplam süresi, **tam saniye** (int).
- Boş girdi → `[]` / `0`.

## Örnek

```python
birlestir([("2026-06-01T10:00", "2026-06-01T12:00"),
           ("2026-06-01T11:00", "2026-06-01T13:00")], "Europe/Istanbul")
# [("2026-06-01T07:00:00Z", "2026-06-01T10:00:00Z")]

toplam_sure([("2026-03-29T00:00", "2026-03-29T06:00")], "Europe/Berlin")
# 18000  (o gece saat 1 saat ileri alındığı için yalnız 5 saat)
```
