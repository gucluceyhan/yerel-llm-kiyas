# Görev: Paralel derleme aşamaları

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane):

```python
class DonguHatasi(Exception):
    dongu: list[str]

class EksikBagimlilik(Exception): ...

def derleme_asamalari(hedefler: list[str], bagimliliklar: dict[str, list[str]]) -> list[list[str]]: ...
```

`bagimliliklar[x]`, `x`'in derlenmeden önce derlenmesi gereken bileşenlerin listesidir. Bilinen tüm bileşenler sözlükte **anahtar** olarak bulunur (bağımlılığı olmayan bileşenin listesi boştur).

## Kurallar

1. Yalnızca `hedefler`'deki bileşenler ve bunlardan (doğrudan veya dolaylı) bağımlılık yoluyla erişilen bileşenler sonuca girer.
2. Her bileşen **olabilecek en erken aşamaya** yerleştirilir: bağımlılığı olmayan bileşen aşama 0'dadır; diğerleri, bağımlılıklarının aşamalarının en büyüğünden bir sonraki aşamadadır.
3. Sonuç, aşama 0'dan başlayan aşamaların listesidir; her aşama içindeki adlar **artan sırada** (Python `str` karşılaştırması) dizilir. Hiç hedef yoksa `[]`.
4. Bir hedef veya erişilen bir bağımlılık sözlükte anahtar olarak yoksa `EksikBagimlilik` fırlatılır.
5. Erişilen bileşenler arasında bir döngü varsa `DonguHatasi` fırlatılır. İstisnanın `dongu` özelliği döngüdeki bileşenlerin listesidir: listedeki her bileşen bir sonrakine, son bileşen de ilkine bağımlıdır; her bileşen bir kez geçer ve liste, **en küçük ad başta olacak şekilde döndürülmüştür** (sıra korunarak). Bir bileşenin kendine bağımlı olması, tek elemanlı bir döngüdür. Erişilen bölgede birden çok döngü varsa bunlardan herhangi biri raporlanabilir (bu kurallara uyduğu sürece).
6. Hedeflerden erişilemeyen bölgedeki döngüler veya eksik bağımlılıklar hata üretmez.
7. Aynı bağımlılığın listede birden çok kez geçmesi veya aynı hedefin birden çok kez verilmesi sorun değildir.
8. Girdiler değiştirilmez.
9. Ölçek: 200 000 bileşenlik doğrusal bir zincir (her biri bir öncekine bağlı) dahil, büyük girdiler birkaç saniyede ve **`RecursionError` olmadan** işlenmelidir.

## Örnek

```python
derleme_asamalari(["uyg", "test"], {
    "uyg": ["kutu", "arac"], "kutu": ["arac"], "arac": [],
    "test": ["arac"], "belge": [],
})
# [["arac"], ["kutu", "test"], ["uyg"]]     ("belge" erişilemediği için yok)

derleme_asamalari(["b"], {"a": ["b"], "b": ["c"], "c": ["a"]})
# DonguHatasi, dongu == ["a", "b", "c"]
```
