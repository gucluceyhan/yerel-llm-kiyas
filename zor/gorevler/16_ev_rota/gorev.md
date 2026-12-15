# Görev: Elektrikli araç için şarj kısıtlı en kısa süre

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane):

```python
def en_kisa_sure(n: int, yollar: list[tuple[int, int, int, int]], baslangic: int, hedef: int,
                 kapasite: int, baslangic_sarj: int, sarj_istasyonlari: dict[int, int]) -> int: ...
```

Düğümler `0 … n-1`'dir. Her yol `(u, v, sure, enerji)` biçiminde **yönlü** bir kenardır: `u`'dan `v`'ye gitmek `sure` dakika sürer ve bataryadan `enerji` birim harcar. Aynı iki düğüm arasında birden çok yol olabilir.

## Kurallar

- Aracın bataryası en fazla `kapasite` birim tutar; yolculuk `baslangic_sarj` birimle başlar.
- Bir yola girmek için bataryada **en az** `enerji` birim olmalıdır (varışta 0 birim kalması serbesttir). Batarya hiçbir zaman negatif olamaz.
- `sarj_istasyonlari[d] = r` ise `d` düğümünde araç istediği kadar **tam sayı** birim şarj edebilir; her birim `r` dakika sürer ve batarya `kapasite`'yi aşamaz. Kısmi şarj serbesttir (tam doldurmak zorunlu değildir). Bir istasyonda birden çok kez (tekrar gelerek) şarj edilebilir.
- Düğümler ve yollar tekrar tekrar kullanılabilir.
- Dönüş: `baslangic`'tan `hedef`'e varmak için gereken **en kısa toplam süre** (yol + şarj süresi). Ulaşılamıyorsa `-1`. `baslangic == hedef` ise `0`.
- Doğrulama → `ValueError`: `n < 1`; herhangi bir düğüm numarası (başlangıç, hedef, yol uçları, istasyon anahtarları) aralık dışında; `kapasite < 0`; `baslangic_sarj` `0 … kapasite` dışında; `sure < 0` veya `enerji < 0`; istasyon şarj süresi `r < 1`.
- Ölçek: `n <= 1000`, yol sayısı `<= 5000`, `kapasite <= 60`. Bu boyutlarda birkaç saniyede çalışmalıdır.

## Örnek

```python
# 0 yavaş istasyon (birim başına 5 dk), 1 hızlı istasyon (birim başına 1 dk)
en_kisa_sure(3, [(0, 1, 1, 3), (1, 2, 1, 10)], 0, 2,
             kapasite=10, baslangic_sarj=0, sarj_istasyonlari={0: 5, 1: 1})
# 27  -> 0'da yalnız 3 birim (15 dk), yol (1), 1'de 10 birim (10 dk), yol (1)
```
