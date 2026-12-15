# Görev: TC Kimlik Numarası ve TR IBAN doğrulama

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane):

```python
def tckn_gecerli(s: str) -> bool: ...
def tckn_tamamla(ilk9: str) -> str: ...
def iban_gecerli(s: str) -> bool: ...
def iban_bicimle(s: str) -> str: ...
def iban_olustur(banka_kodu: str, hesap_no: str) -> str: ...
```

"Rakam" bu görevde **yalnızca ASCII `0`–`9`** demektir (ör. `"²"` veya Arapça-Hint rakamları rakam sayılmaz).

## TC Kimlik Numarası

`d1 … d11` haneleri için geçerlilik koşulları:

1. Tam 11 rakam; `d1 != 0`.
2. `d10 = ((d1 + d3 + d5 + d7 + d9) * 7 - (d2 + d4 + d6 + d8)) mod 10` (matematiksel mod, sonuç 0–9).
3. `d11 = (d1 + d2 + … + d10) mod 10`.

- `tckn_gecerli(s)`: koşulların hepsi sağlanıyorsa `True`. `s` `str` değilse veya biçim yanlışsa **istisna fırlatmaz**, `False` döndürür. Boşluk vb. hiçbir ek karakter kabul edilmez.
- `tckn_tamamla(ilk9)`: ilk 9 haneden (9 rakam, ilk hane 0 değil) geçerli 11 haneli numarayı üretir. Geçersiz girdi → `ValueError`.

## TR IBAN

Yapı (boşluksuz hâli, toplam **26** karakter):
`TR` + 2 kontrol hanesi + 5 haneli banka kodu + 1 rezerv hane (**mutlaka `0`**) + 16 karakterlik hesap numarası (ASCII büyük harf veya rakam).

Doğrulama (ISO 13616 mod-97): ilk 4 karakter sona taşınır, her harf sayıya çevrilir (`A=10, B=11, …, Z=35`), oluşan sayı `mod 97 == 1` olmalıdır.

- `iban_gecerli(s)`: Girdideki **boşluk karakterleri (`' '`)** yok sayılır (başka hiçbir karakter yok sayılmaz); harfler büyük/küçük duyarsızdır. Yapı + mod-97 kontrolü geçerse `True`. `str` değilse veya biçim yanlışsa `False` (istisna yok).
- `iban_bicimle(s)`: Geçerli bir IBAN'ı büyük harfli, 4'lü gruplar hâlinde tek boşlukla ayrılmış biçime çevirir (`"TR12 3456 …  12"`; son grup 2 karakterdir). Geçersizse `ValueError`.
- `iban_olustur(banka_kodu, hesap_no)`: `banka_kodu` tam 5 rakam; `hesap_no` 1–16 karakter, ASCII harf/rakam (küçük harf büyüğe çevrilir) ve **soldan sıfırla 16 karaktere tamamlanır**. Rezerv hane `0`'dır. Kontrol haneleri `98 - (… mod 97)` ile hesaplanır ve **her zaman 2 hane** yazılır (`"02"` gibi). Boşluksuz, büyük harfli 26 karakterlik IBAN döndürür. Geçersiz girdi → `ValueError`.

## Örnekler

```python
tckn_gecerli("10000000146")   # True
tckn_tamamla("100000001")     # "10000000146"
iban_olustur("00061", "1234") # 26 karakterlik geçerli bir TR IBAN
```
