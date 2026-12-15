import random

import pytest

from cozum import kararli_donemler as kd


def kaba(a, k, m=1):
    n = len(a)
    if n == 0:
        return (0, 0, -1)
    sayi, en, bas = 0, 0, -1
    for i in range(n):
        for j in range(i + 1, n + 1):
            w = a[i:j]
            if max(w) - min(w) <= k:
                if j - i >= m:
                    sayi += 1
                if j - i > en:
                    en, bas = j - i, i
    return (sayi, en, bas)


def test_ornek():
    assert kd([1, 3, 2, 6], 2) == (7, 3, 0)
    assert kd([1, 3, 2, 6], 2, min_uzunluk=2) == (3, 3, 0)


def test_bos():
    assert kd([], 5) == (0, 0, -1)
    assert kd([], 0, 3) == (0, 0, -1)


def test_tek():
    assert kd([42], 0) == (1, 1, 0)
    assert kd([42], 0, 2) == (0, 1, 0)


def test_k_sifir():
    assert kd([2, 2, 3, 3, 3, 2], 0) == (3 + 6 + 1, 3, 2)


def test_esit_uzunlukta_en_kucuk_baslangic():
    assert kd([5, 5, 9, 9, 1, 1], 0) == (9, 2, 0)
    assert kd([1, 9, 9, 1, 1, 1, 7, 7, 7], 0) == kaba([1, 9, 9, 1, 1, 1, 7, 7, 7], 0)


def test_negatif_degerler():
    a = [-5, -3, -4, 10, -100, -101]
    assert kd(a, 2) == kaba(a, 2)


def test_min_uzunluk_buyuk():
    a = [1, 2, 3, 4]
    assert kd(a, 10, min_uzunluk=4) == (1, 4, 0)
    assert kd(a, 10, min_uzunluk=5) == (0, 4, 0)


def test_gecersiz():
    with pytest.raises(ValueError):
        kd([1, 2], -1)
    with pytest.raises(ValueError):
        kd([1, 2], 1, 0)


@pytest.mark.parametrize("tohum", range(6))
def test_rastgele_kaba_kuvvet(tohum):
    rnd = random.Random(tohum)
    for _ in range(40):
        n = rnd.randint(1, 40)
        a = [rnd.randint(-6, 6) for _ in range(n)]
        k = rnd.randint(0, 7)
        m = rnd.randint(1, 5)
        assert kd(a, k, m) == kaba(a, k, m), (a, k, m)


def test_perf_hepsi_esit():
    n = 300_000
    assert kd([7] * n, 0) == (n * (n + 1) // 2, n, 0)


def test_perf_hepsi_esit_min_uzunluk():
    n = 300_000
    m = 1000
    beklenen = sum(L - m + 1 for L in range(m, n + 1))
    assert kd([7] * n, 0, m) == (beklenen, n, 0)


def test_perf_artan_buyuk_k():
    n = 300_000
    sonuc = kd(list(range(n)), 10 ** 9)
    assert sonuc == (n * (n + 1) // 2, n, 0)


def test_perf_rastgele_yuruyus():
    rnd = random.Random(11)
    a, x = [], 0
    for _ in range(300_000):
        x += rnd.randint(-3, 3)
        a.append(x)
    s, en, bas = kd(a, 60)
    assert en > 0 and 0 <= bas < len(a)
    w = a[bas:bas + en]
    assert max(w) - min(w) <= 60
    if bas + en < len(a):
        w2 = a[bas:bas + en + 1]
        assert max(w2) - min(w2) > 60
    assert s >= len(a)


def test_perf_testere():
    n = 300_000
    a = [i % 1000 for i in range(n)]
    s, en, bas = kd(a, 998)
    assert (en, bas) == (999, 0)
    # her sağ uç için en uzun geçerli dilim: 999 ve sonrasındaki 0 birlikte olamaz
    assert s == sum(min(r + 1, (r % 1000) + 1 if r % 1000 != 999 else 999) for r in range(n))
