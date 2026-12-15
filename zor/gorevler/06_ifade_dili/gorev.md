# Görev: Küçük bir ifade dili yorumlayıcısı

`cozum.py` adlı tek bir Python 3.11+ dosyası yaz (yalnız standart kütüphane). `eval`, `exec`, `compile` ve `ast` modülü **kullanılmamalıdır**; dil Python'dan farklıdır.

```python
class EvalError(Exception): ...
class ParseError(EvalError): ...
class UnknownNameError(EvalError): ...

def evaluate(src: str, env: dict | None = None) -> int | float | bool: ...
```

## Sözcükler

- Sayılar: `123` (int) veya `12.5` (float; noktanın **iki yanında da** en az bir rakam olmalı — `1.` ve `.5` geçersizdir). İşaretli sayı sözcüğü yoktur; `-3` tekli eksi işlecidir. Üs gösterimi (`1e3`) yoktur.
- Anahtar sözcükler: `true`, `false`.
- Tanımlayıcılar: `[A-Za-z_][A-Za-z0-9_]*` (anahtar sözcükler hariç).
- İşleçler ve noktalama: `? : || && == != < <= > >= + - * / % ^ ! ( ) ,`
- Boşluklar her yerde serbesttir. Başka her karakter (ör. `&` tek başına, `=` tek başına, `$`) `ParseError` verir.

## Dilbilgisi ve öncelik (düşükten yükseğe)

1. `koşul ? a : b` — üçlü işleç, **sağdan birleşir** (`x ? a : y ? b : c` = `x ? a : (y ? b : c)`). Yalnız seçilen dal değerlendirilir.
2. `||` — mantıksal veya, kısa devre.
3. `&&` — mantıksal ve, kısa devre.
4. `== != < <= > >=` — karşılaştırma; **zincirlenebilir**: `a < b <= c`, `a < b && b <= c` anlamına gelir (her işlenen en fazla bir kez değerlendirilir; zincir ilk yanlışta durur ve kalan işlenenler değerlendirilmez).
5. `+ -` (ikili, soldan birleşir)
6. `* / %` (soldan birleşir)
7. Tekli `-`, `+`, `!`
8. `^` — üs alma, **sağdan birleşir** ve tekli işleçlerden **daha sıkı** bağlanır: `-2^2 == -4`, `2^3^2 == 512`. Üssün sağ tarafında tekli işleç olabilir: `2^-1 == 0.5`.
9. Birincil: sayı, `true`/`false`, tanımlayıcı, fonksiyon çağrısı `ad(arg, ...)`, parantezli ifade.

Ayrıştırılamayan girdi (boş metin, eksik parantez, fazladan sözcük vb.) → `ParseError`.

## Anlambilim

- **Sayı** = `int` veya `float` (`bool` sayı sayılmaz). **Mantıksal** = `bool`.
- Aritmetik işleçler (`+ - * / % ^`, tekli `-`/`+`) yalnız sayılarla çalışır; işlenenlerden biri `bool` ise `EvalError`.
- `/` her zaman gerçek bölmedir (float döner). `%` Python'daki gibi (sonuç böleninin işaretini alır). `^` Python'un `**` işlemi gibidir (`2^10 == 1024` int, `2^-1 == 0.5`).
- Sıfıra bölme / sıfıra göre mod / `0^-1` → `EvalError` (Python'un `ZeroDivisionError`'ı dışarı sızmamalı). Taşma (`OverflowError`) da `EvalError` olur.
- `< <= > >=` yalnız iki sayı arasında; aksi `EvalError`.
- `==` ve `!=` her tür arasında kullanılabilir; ancak **bir `bool` ile bir sayı asla eşit değildir** (`true == 1` → `false`). Sayılar sayısal karşılaştırılır (`1 == 1.0` → `true`).
- Doğruluk değeri (`&&`, `||`, `!`, `?:` koşulu için): `bool` kendisi; sayı için sıfırdan farklı olması.
- `&&`, `||`, `!` her zaman **`bool`** döndürür (`2 && 3` → `true`, işlenen değil).
- Karşılaştırmalar `bool` döndürür.
- Tanımlayıcı değeri `env` sözlüğünden okunur; yoksa `UnknownNameError`. `env` değeri `int`/`float`/`bool` değilse `EvalError`.
- Fonksiyonlar (yalnızca bunlar, ayrı bir ad alanında): `min(x, ...)` ve `max(x, ...)` (en az 1 argüman, hepsi sayı; değerin kendisini döndürür), `abs(x)` (tam 1 sayı). Bilinmeyen fonksiyon adı → `UnknownNameError`; yanlış argüman sayısı veya türü → `EvalError`. Fonksiyon argümanlarının hepsi değerlendirilir.
- `ParseError` ve `UnknownNameError` `EvalError`'ın alt sınıflarıdır.

## Ölçek

En az 100 seviye iç içe parantez ve 5000 terimli düz ifadeler (`0 + 1 + 2 + ... + 4999`) hatasız (ör. `RecursionError` olmadan) değerlendirilebilmelidir.

## Örnekler

```python
evaluate("1 + 2 * 3")                      # 7
evaluate("-2 ^ 2")                         # -4
evaluate("x > 3 ? 1/0 : 7", {"x": 2})      # 7   (1/0 değerlendirilmez)
evaluate("0 < x <= 10 && !hata", {"x": 5, "hata": False})  # True
```
