# Görev: SQL benzeri mini sorgu dili

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane):

```python
class SorguHatasi(Exception): ...

def sorgula(satirlar: list[dict], sorgu: str) -> list[dict]: ...
```

`satirlar` sözlüklerden oluşan bir listedir; değerler `None`, `bool`, `int`, `float` veya `str` olabilir. Sözlükte bulunmayan bir alan `NULL` (`None`) sayılır.

## Sözdizimi

```
SELECT secim [WHERE kosul] [ORDER BY sirala {, sirala}] [LIMIT n [OFFSET m]]

secim   := '*' | alan {, alan}
sirala  := alan [ASC | DESC]          (varsayılan ASC)
kosul   := ve {OR ve}
ve      := degil {AND degil}
degil   := NOT degil | oge
oge     := '(' kosul ')'
         | islenen karsilastirma islenen
         | islenen IS [NOT] NULL
         | islenen [NOT] IN '(' sabit {, sabit} ')'
karsilastirma := = | != | <> | < | <= | > | >=
islenen := alan | sabit
sabit   := sayi | 'metin' | NULL | TRUE | FALSE
```

- Anahtar sözcükler (`SELECT WHERE ORDER BY ASC DESC LIMIT OFFSET AND OR NOT IS NULL IN TRUE FALSE`) büyük/küçük harf duyarsızdır. Alan adları `[A-Za-z_][A-Za-z0-9_]*` biçimindedir ve **büyük/küçük harf duyarlıdır**; anahtar sözcükler alan adı olamaz.
- Sayı: `-?[0-9]+(\.[0-9]+)?` (noktalı ise float, değilse int).
- Metin: tek tırnak içinde; içerideki tek tırnak `''` ile yazılır (`'O''Neil'` → `O'Neil`).
- `<>`, `!=` ile aynıdır. `n` ve `m` negatif olmayan tam sayılardır. Cümlecikler yalnız yukarıdaki sırayla gelebilir.
- Sözdizimi hatası, `SELECT` listesinde aynı alanın iki kez geçmesi, kapanmamış metin, boş `IN ()` vb. her durumda `SorguHatasi`.

## Anlambilim — üç değerli mantık

Değer türleri dört gruptur: **mantıksal** (`bool`), **sayı** (`int`/`float`, `bool` hariç), **metin** (`str`), **NULL**.

- Karşılaştırmada işlenenlerden biri NULL ise sonuç **BİLİNMİYOR**'dur (`x = NULL` dahil).
- Farklı gruplardan iki değer karşılaştırılırsa (ör. sayı ile metin, `TRUE` ile `1`) sonuç **BİLİNMİYOR**'dur.
- Aynı gruptaki değerler Python'daki gibi karşılaştırılır (`72 = 72.0` doğru; metinler kod noktasına göre).
- `IS NULL` / `IS NOT NULL` asla BİLİNMİYOR olmaz.
- `x IN (a, b, …)`: `x` NULL ise BİLİNMİYOR. Listede `x` ile aynı grupta ve eşit bir öğe varsa DOĞRU. Yoksa listede NULL varsa BİLİNMİYOR, yoksa YANLIŞ. (Farklı gruptaki öğeler sadece "eşit değil" sayılır.) `NOT IN`, `IN` sonucunun `NOT`'udur.
- `NOT BİLİNMİYOR = BİLİNMİYOR`. `AND`: herhangi biri YANLIŞ ise YANLIŞ, değilse herhangi biri BİLİNMİYOR ise BİLİNMİYOR, değilse DOĞRU. `OR`: herhangi biri DOĞRU ise DOĞRU, değilse herhangi biri BİLİNMİYOR ise BİLİNMİYOR, değilse YANLIŞ.
- `WHERE` yalnız koşulu **DOĞRU** olan satırları tutar.

## Sıralama, sınırlama, seçim

- `ORDER BY` her anahtar için değerleri şu sırayla dizer: mantıksal < sayı < metin < NULL; aynı grup içinde doğal sıra. `DESC` o anahtarın sırasını tamamen ters çevirir (yani `DESC`'te NULL'lar başa gelir). Birden çok anahtar soldan sağa önceliklidir. Sıralama **kararlıdır**: tüm anahtarları eşit satırlar girdi sırasını korur. `ORDER BY` yoksa girdi sırası korunur. Seçilmeyen bir alana göre de sıralanabilir.
- `LIMIT n OFFSET m`: sıralamadan sonra ilk `m` satırı atla, en fazla `n` satır al.
- `SELECT *`: her satırın **kopyası** (yeni dict) döner. Alan listesi verilirse, her çıktı satırı yalnız bu alanları **verilen sırada** içerir; satırda olmayan alanın değeri `None`'dır.
- Girdi listesi ve sözlükleri değiştirilmez.

## Örnek

```python
satirlar = [{"ad": "Ayşe", "yas": 34}, {"ad": "Bora", "yas": None}, {"ad": "Cem", "yas": 29}]
sorgula(satirlar, "SELECT ad WHERE NOT (yas > 30) ORDER BY ad DESC")
# [{"ad": "Cem"}]          (Bora'nın yaşı NULL olduğu için koşul BİLİNMİYOR)
```
