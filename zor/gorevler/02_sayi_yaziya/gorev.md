# Görev: Sayıyı ve para tutarını Türkçe yazıya çevirme

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane):

```python
def sayi_yaziya(n: int) -> str: ...
def tutar_yaziya(tutar: str) -> str: ...
```

## `sayi_yaziya(n)`

Bir tam sayıyı Türkçe okunuşuna çevirir. Kurallar:

- Kelimeler **tek boşlukla** ayrılır, tamamı küçük harftir, baş/son boşluk yoktur.
- Birler: sıfır, bir, iki, üç, dört, beş, altı, yedi, sekiz, dokuz. Onlar: on, yirmi, otuz, kırk, elli, altmış, yetmiş, seksen, doksan.
- Yüzler: `100` → `"yüz"` (asla "bir yüz"), `200` → `"iki yüz"`.
- Büyük basamaklar (1000'in kuvvetleri): bin, milyon, milyar, trilyon, katrilyon, kentilyon (10^18).
- Binler grubu `1` ise yalnız `"bin"` yazılır (`1000` → `"bin"`, `1001000` → `"bir milyon bin"`); ama milyon ve üstü için `"bir"` yazılır (`1000000` → `"bir milyon"`).
- Değeri sıfır olan gruplar atlanır (`1000001` → `"bir milyon bir"`).
- `0` → `"sıfır"`. Negatif sayılar `"eksi "` önekiyle yazılır (`-15` → `"eksi on beş"`).
- Desteklenen aralık: `-(10**21 - 1)` … `10**21 - 1`. Dışındaysa `ValueError`.
- `n` bir `int` değilse **veya `bool` ise** `TypeError` fırlatılır (`True` geçersizdir).

## `tutar_yaziya(tutar)`

Metin olarak verilen bir para tutarını `"<lira kısmı> lira <kuruş kısmı> kuruş"` biçiminde yazar.

- Girdi biçimi: bir veya daha fazla ASCII rakam, isteğe bağlı olarak ondalık ayırıcı (`.` **veya** `,`) ve ardından **1 ya da 2** ASCII rakam. Baş/son boşluk kabul edilmez. İşaret (`+`/`-`), binlik ayırıcı, boş metin ve başka her biçim `ValueError` verir. Girdi `str` değilse `TypeError`.
- Ondalık kısım kuruştur: `"12.5"` → 50 kuruş, `"12.05"` → 5 kuruş.
- Lira ve kuruş kısımları `sayi_yaziya` kurallarıyla yazılır.
- Kuruş 0 ise yalnız lira yazılır: `"7.00"` → `"yedi lira"`.
- Lira 0 ve kuruş > 0 ise yalnız kuruş yazılır: `"0,05"` → `"beş kuruş"`.
- İkisi de 0 ise `"sıfır lira"`.
- Lira kısmı `sayi_yaziya` aralığını aşarsa `ValueError`. Baştaki sıfırlar serbesttir (`"007"` → `"yedi lira"`).

## Örnekler

```python
sayi_yaziya(1984)        # "bin dokuz yüz seksen dört"
sayi_yaziya(2_001_100)   # "iki milyon bin yüz"
tutar_yaziya("1234,5")   # "bin iki yüz otuz dört lira elli kuruş"
```
