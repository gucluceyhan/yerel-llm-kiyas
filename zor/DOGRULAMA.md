# Doğrulama — zor kod yazma test seti

Tarih: 2026-12-08. Komut: `python3 dogrula.py` (her test için `conftest.py` ile 10 sn SIGALRM zaman aşımı, `--tb=line`).

| Görev | Başlık | Kategori | Zorluk | Test | Referans | Naif | Naif düşen |
|---|---|---|---|---|---|---|---|
| 01_tr_siralama | Türkçe büyük/küçük harf ve alfabetik sıralama | turkce_metin | 2 | 28 | 28/28 | 14/28 | %50 |
| 02_sayi_yaziya | Sayıyı ve tutarı Türkçe yazıya çevirme | turkce_metin | 1 | 57 | 57/57 | 40/57 | %30 |
| 03_tckn_iban | TC kimlik no ve TR IBAN doğrulama/üretme | turkce_metin | 1 | 39 | 39/39 | 17/39 | %56 |
| 04_dst_aralik | Yerel saat aralıklarını DST'ye dikkat ederek UTC'de birleştirme | zaman_tarih | 2 | 21 | 21/21 | 12/21 | %43 |
| 05_cron_sonraki | Cron ifadesi ayrıştırıcı ve sonraki çalışma zamanları | ayristirici_zaman | 3 | 42 | 42/42 | 30/42 | %29 |
| 06_ifade_dili | Küçük ifade dili yorumlayıcısı | ayristirici_yorumlayici | 3 | 65 | 65/65 | 33/65 | %49 |
| 07_mini_sorgu | SQL benzeri mini sorgu dili (üç değerli mantık) | ayristirici_yorumlayici | 2 | 51 | 51/51 | 21/51 | %59 |
| 08_ttl_lru | TTL'li LRU önbellek | durumlu_sistem | 1 | 23 | 23/23 | 12/23 | %48 |
| 09_token_bucket | Anahtar başına + global token-bucket hız sınırlayıcı | durumlu_sistem | 2 | 24 | 24/24 | 9/24 | %62 |
| 10_async_sinirli | asyncio ile sınırlı paralellik, zaman aşımı ve iptal | asyncio | 3 | 22 | 22/22 | 14/22 | %36 |
| 11_singleflight | asyncio 'tek uçuş' (istek birleştirme) | asyncio | 2 | 15 | 15/15 | 9/15 | %40 |
| 12_hata_kayan_pencere | Hata ayıklama: zaman tabanlı kayan pencere istatistikleri | hata_ayiklama | 2 | 19 | 19/19 | 12/19 | %37 |
| 13_kararli_donem | Kararlı dönemler: max-min ≤ k alt dizileri | algoritma_performans | 2 | 19 | 19/19 | 13/19 | %32 |
| 14_esik_asimi | Zaman serisinde eşik aşımı dönemleri ve enerji integrali | veri_isleme | 2 | 27 | 27/27 | 15/27 | %44 |
| 15_derleme_sirasi | Bağımlılık çözümleme: paralel derleme aşamaları ve döngü raporu | graf_planlama | 1 | 23 | 23/23 | 13/23 | %43 |
| 16_ev_rota | Elektrikli araç için şarj kısıtlı en kısa süre | graf_planlama | 3 | 40 | 40/40 | 17/40 | %58 |

Toplam: 515 test; referans 515/515; naif 281/515 (%55 geçer).

## Determinizm
- Python 3.13.3 / pytest 9.0.3: iki ardışık tam koşu satır satır AYNI.
- Python 3.11.15 / pytest 7.4.4 (ayrı bir venv; `zor_kos.py` model çözümlerini bununla koştu — `ZOR_PYTEST_PY`): referanslar 16/16 görevde %100; tek fark `05` naif 31/42 (3.13'te 30/42) — naifin dakika-dakika döngüsü 10 sn sınırına yakın, yani fark referansta değil naifin zamanlamasında.

## Ham çıktı (Python 3.13, 1. koşu)
```
01_tr_siralama               referans 28/28  naif 14/28
    ref : 28 passed in 1.62s
    naif: 14 failed, 14 passed in 1.08s
02_sayi_yaziya               referans 57/57  naif 40/57
    ref : 57 passed in 0.02s
    naif: 17 failed, 40 passed in 0.02s
03_tckn_iban                 referans 39/39  naif 17/39
    ref : 39 passed in 0.02s
    naif: 22 failed, 17 passed in 0.03s
04_dst_aralik                referans 21/21  naif 12/21
    ref : 21 passed in 0.08s
    naif: 9 failed, 12 passed in 0.07s
05_cron_sonraki              referans 42/42  naif 30/42
    ref : 42 passed in 0.03s
    naif: 12 failed, 30 passed in 33.82s
06_ifade_dili                referans 65/65  naif 33/65
    ref : 65 passed in 0.04s
    naif: 32 failed, 33 passed in 0.04s
07_mini_sorgu                referans 51/51  naif 21/51
    ref : 51 passed in 0.10s
    naif: 30 failed, 21 passed in 0.08s
08_ttl_lru                   referans 23/23  naif 12/23
    ref : 23 passed in 0.19s
    naif: 11 failed, 12 passed in 10.03s
09_token_bucket              referans 24/24  naif 9/24
    ref : 24 passed in 0.13s
    naif: 15 failed, 9 passed in 0.12s
10_async_sinirli             referans 22/22  naif 14/22
    ref : 22 passed in 2.14s
    naif: 8 failed, 14 passed, 3 warnings in 12.08s
11_singleflight              referans 15/15  naif 9/15
    ref : 15 passed in 0.88s
    naif: 6 failed, 9 passed in 0.75s
12_hata_kayan_pencere        referans 19/19  naif 12/19
    ref : 19 passed in 0.27s
    naif: 7 failed, 12 passed in 10.16s
13_kararli_donem             referans 19/19  naif 13/19
    ref : 19 passed in 0.42s
    naif: 6 failed, 13 passed in 50.06s
14_esik_asimi                referans 27/27  naif 15/27
    ref : 27 passed in 0.32s
    naif: 12 failed, 15 passed in 0.16s
15_derleme_sirasi            referans 23/23  naif 13/23
    ref : 23 passed in 0.34s
    naif: 10 failed, 13 passed in 0.15s
16_ev_rota                   referans 40/40  naif 17/40
    ref : 40 passed in 0.25s
    naif: 23 failed, 17 passed in 0.26s
```

## Ham çıktı (Python 3.11 venv)
```
01_tr_siralama               referans 28/28  naif 14/28
    ref : 28 passed in 1.59s
    naif: 14 failed, 14 passed in 1.09s
02_sayi_yaziya               referans 57/57  naif 40/57
    ref : 57 passed in 0.02s
    naif: 17 failed, 40 passed in 0.02s
03_tckn_iban                 referans 39/39  naif 17/39
    ref : 39 passed in 0.02s
    naif: 22 failed, 17 passed in 0.03s
04_dst_aralik                referans 21/21  naif 12/21
    ref : 21 passed in 0.11s
    naif: 9 failed, 12 passed in 0.08s
05_cron_sonraki              referans 42/42  naif 31/42
    ref : 42 passed in 0.03s
    naif: 11 failed, 31 passed in 30.42s
06_ifade_dili                referans 65/65  naif 33/65
    ref : 65 passed in 0.04s
    naif: 32 failed, 33 passed in 0.04s
07_mini_sorgu                referans 51/51  naif 21/51
    ref : 51 passed in 0.09s
    naif: 30 failed, 21 passed in 0.08s
08_ttl_lru                   referans 23/23  naif 12/23
    ref : 23 passed in 0.16s
    naif: 11 failed, 12 passed in 10.03s
09_token_bucket              referans 24/24  naif 9/24
    ref : 24 passed in 0.13s
    naif: 15 failed, 9 passed in 0.12s
10_async_sinirli             referans 22/22  naif 14/22
    ref : 22 passed in 2.16s
    naif: 8 failed, 14 passed, 4 warnings in 12.10s
11_singleflight              referans 15/15  naif 9/15
    ref : 15 passed in 0.90s
    naif: 6 failed, 9 passed in 0.76s
12_hata_kayan_pencere        referans 19/19  naif 12/19
    ref : 19 passed in 0.20s
    naif: 7 failed, 12 passed in 10.12s
13_kararli_donem             referans 19/19  naif 13/19
    ref : 19 passed in 0.30s
    naif: 6 failed, 13 passed in 50.05s
14_esik_asimi                referans 27/27  naif 15/27
    ref : 27 passed in 0.26s
    naif: 12 failed, 15 passed in 0.14s
15_derleme_sirasi            referans 23/23  naif 13/23
    ref : 23 passed in 0.40s
    naif: 10 failed, 13 passed in 0.17s
16_ev_rota                   referans 40/40  naif 17/40
    ref : 40 passed in 0.19s
    naif: 23 failed, 17 passed in 0.21s
```
