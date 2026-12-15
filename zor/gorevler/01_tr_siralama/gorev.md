# Görev: Türkçe büyük/küçük harf dönüşümü ve alfabetik sıralama

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane). Dosya aşağıdaki dört fonksiyonu içermelidir.

```python
def tr_lower(s: str) -> str: ...
def tr_upper(s: str) -> str: ...
def tr_title(s: str) -> str: ...
def tr_sort(words: list[str], reverse: bool = False) -> list[str]: ...
```

## 1. `tr_lower` / `tr_upper`

Türkçe kurallarına göre küçük/büyük harfe çevirir:

- `I` ↔ `ı` (noktasız) ve `İ` ↔ `i` (noktalı) eşleşir. Yani `tr_lower("I") == "ı"`, `tr_lower("İ") == "i"`, `tr_upper("i") == "İ"`, `tr_upper("ı") == "I"`.
- Diğer tüm karakterler için, o **tek karakter** üzerinde Python'un `str.lower()` / `str.upper()` sonucu kullanılır (ör. `tr_upper("ß") == "SS"`, `tr_lower("Ç") == "ç"`).
- Sonuçta birleştirici nokta (U+0307) gibi fazladan karakter **oluşmamalıdır**: `tr_lower("İSTANBUL") == "istanbul"`.

## 2. `tr_title`

Metni "kelimelere" ayırır ve her kelimenin ilk karakterini `tr_upper`, kalan karakterlerini `tr_lower` ile dönüştürür.

- Kelime ayırıcıları **yalnızca** boşluk karakterleri (`str.isspace()` olanlar) ve tire `-` karakteridir. Ayırıcılar çıktıda aynen korunur.
- Kesme işareti (`'`) ayırıcı DEĞİLDİR: `tr_title("istanbul'DA") == "İstanbul'da"`.
- Ardışık ayırıcılar, baştaki/sondaki ayırıcılar aynen korunur.

Örnek: `tr_title("ışık  ılık-İNCE yol") == "Işık  Ilık-İnce Yol"`.

## 3. `tr_sort`

Kelimeleri Türk alfabesine göre sıralayıp **yeni bir liste** döndürür (girdi listesi değiştirilmez).

**Birincil karşılaştırma** — kelimeler karakter karakter, büyük/küçük harf duyarsız (`tr_lower` ile) karşılaştırılır. Her karakterin sıra değeri:

1. Harf olmayan ve rakam olmayan karakterler (boşluk, noktalama vb.) en önce gelir; kendi aralarında Unicode kod noktasına göre sıralanır.
2. Ardından ASCII rakamlar `0`–`9` (kendi aralarında rakam sırasıyla; doğal sayı sıralaması YAPILMAZ, yani `"10"` < `"2"`).
3. En son harfler, şu sırayla: `a b c ç d e f g ğ h ı i j k l m n o ö p q r s ş t u ü v w x y z`.
   - Şapkalı harfler birincil karşılaştırmada şapkasız hâli gibi sayılır: `â`→`a`, `î`→`i`, `û`→`u` (büyük hâlleri de aynı şekilde).
   - Bu listede olmayan diğer harfler (ör. `é`, `ñ`) 1. maddedeki gruba girer (kod noktasına göre, en önce).
4. Bir kelime diğerinin öneki ise kısa olan önce gelir (`"ab"` < `"abc"`).

**İkincil karşılaştırma** (birincil olarak eşit olan kelimeler için):

1. Soldan sağa ilk büyük/küçük harf farkı olan konumda **küçük harfli** olan önce gelir (`"ırmak"` < `"Irmak"`).
2. Hâlâ eşitse, soldan sağa ilk şapka farkı olan konumda **şapkasız** olan önce gelir (`"hala"` < `"hâlâ"`).
3. Tamamen eşit anahtarlı kelimeler girdi sırasını korur (kararlı sıralama).

`reverse=True` verilirse sonuç, `sorted(..., reverse=True)` anlamında tam ters sıradadır (eşit anahtarlılar yine girdi sırasını korur).

Performans: 200 000 kelimelik bir liste birkaç saniye içinde sıralanmalıdır.

## Örnekler

```python
tr_sort(["şeker", "su", "sıra", "sinek", "çay", "cam", "ceviz"])
# ["cam", "ceviz", "çay", "sıra", "sinek", "su", "şeker"]

tr_sort(["İnci", "ılık", "Irmak", "ilik", "ırmak"])
# ["ılık", "ırmak", "Irmak", "ilik", "İnci"]
```
