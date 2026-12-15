import random

import pytest

from cozum import HizSinirlayici


class Saat:
    def __init__(self, t=0.0):
        self.t = t

    def __call__(self):
        return self.t


def yeni(o=1, k=2, go=10, gk=3, t=0.0):
    s = Saat(t)
    return HizSinirlayici(o, k, go, gk, saat=s), s


def test_ornek():
    h, s = yeni()
    assert [h.izin("a"), h.izin("a"), h.izin("a")] == [True, True, False]
    assert h.izin("b") is True
    assert h.izin("b") is False
    assert h.kalan("b") == pytest.approx(1.0)
    assert h.bekleme("b") == pytest.approx(0.1)


def test_dolu_baslar_ve_dolum():
    h, s = yeni(o=2, k=4, go=100, gk=100)
    for _ in range(4):
        assert h.izin("x")
    assert not h.izin("x")
    s.t = 0.5
    assert h.izin("x")
    assert not h.izin("x")
    s.t = 100
    assert h.kalan("x") == pytest.approx(4.0)


def test_global_reddi_anahtardan_dusmez():
    h, s = yeni(o=1, k=2, go=100, gk=1)
    assert h.izin("a")
    assert not h.izin("b")
    assert h.kalan("b") == pytest.approx(2.0)
    s.t = 0.01
    assert h.izin("b")
    assert h.kalan("b") == pytest.approx(1.0, abs=0.02)


def test_anahtar_reddi_globalden_dusmez():
    h, s = yeni(o=0.001, k=1, go=0.001, gk=2)
    assert h.izin("a")
    assert not h.izin("a")
    assert not h.izin("a")
    assert h.izin("b")  # global'de hâlâ 1 jeton olmalı


def test_maliyet_kesirli():
    h, s = yeni(o=1, k=1, go=10, gk=10)
    assert h.izin("a", 0.4)
    assert h.izin("a", 0.6)
    assert not h.izin("a", 0.1)


def test_kayan_nokta_toleransi():
    h, s = yeni(o=1, k=1, go=100, gk=100)
    assert h.izin("a")
    for _ in range(10):
        s.t += 0.1
    assert h.izin("a")


def test_tolerans_birikimli_maliyet():
    h, s = yeni(o=1e-6, k=1, go=100, gk=100)
    for _ in range(10):
        assert h.izin("a", 0.1)
    assert h.kalan("a") >= 0.0
    assert not h.izin("a", 0.1)


def test_saat_geri_gider():
    h, s = yeni(o=1, k=5, go=100, gk=100, t=10.0)
    for _ in range(5):
        assert h.izin("a")
    s.t = 5.0
    assert h.kalan("a") == pytest.approx(0.0)
    assert not h.izin("a")
    s.t = 10.5
    assert h.kalan("a") == pytest.approx(0.5)
    s.t = 11.0
    assert h.izin("a")


def test_saat_geri_global():
    h, s = yeni(o=100, k=100, go=1, gk=1, t=10.0)
    assert h.izin("a")
    s.t = 0.0
    assert not h.izin("b")
    s.t = 10.9
    assert not h.izin("b")
    s.t = 11.0
    assert h.izin("b")


def test_bekleme_anahtar():
    h, s = yeni(o=2, k=4, go=100, gk=100)
    for _ in range(4):
        h.izin("a")
    assert h.bekleme("a") == pytest.approx(0.5)
    assert h.bekleme("a", 3) == pytest.approx(1.5)
    assert h.bekleme("yeni") == 0.0


def test_bekleme_global_baskin():
    h, s = yeni(o=100, k=10, go=1, gk=2)
    h.izin("a", 2)
    assert h.bekleme("b") == pytest.approx(1.0)
    assert h.bekleme("b", 2) == pytest.approx(2.0)


def test_bekleme_tuketmez_ve_yeterli():
    h, s = yeni(o=3, k=3, go=7, gk=3)
    h.izin("a", 3)
    w = h.bekleme("a", 2)
    assert h.kalan("a") == pytest.approx(0.0)
    s.t += w
    assert h.izin("a", 2)


def test_kalan_bilinmeyen():
    h, s = yeni(k=7, gk=9)
    assert h.kalan("hic") == pytest.approx(7.0)


@pytest.mark.parametrize("m", [0, -1, 2.5, 3.5])
def test_gecersiz_maliyet(m):
    h, s = yeni(o=1, k=2.5 if m == 3.5 else 2, go=1, gk=3)
    with pytest.raises(ValueError):
        h.izin("a", m)
    with pytest.raises(ValueError):
        h.bekleme("a", m)


def test_gecersiz_maliyet_global_kapasite():
    h, s = yeni(o=1, k=10, go=1, gk=3)
    with pytest.raises(ValueError):
        h.izin("a", 4)


@pytest.mark.parametrize("args", [(0, 1, 1, 1), (1, 0, 1, 1), (1, 1, -1, 1), (1, 1, 1, 0)])
def test_gecersiz_kurucu(args):
    with pytest.raises(ValueError):
        HizSinirlayici(*args, saat=Saat())


def test_model_rastgele():
    rnd = random.Random(5)
    h, s = yeni(o=0.7, k=3, go=4, gk=6)
    kov = {}
    g = [6.0, 0.0]

    def doldur(b, o, k):
        if s.t > b[1]:
            b[0] = min(k, b[0] + o * (s.t - b[1]))
            b[1] = s.t

    for _ in range(3000):
        s.t += rnd.choice([0, 0.05, 0.3, 1.0, -0.2])
        a = rnd.randint(0, 9)
        m = rnd.choice([0.5, 1, 1, 2])
        b = kov.setdefault(a, [3.0, s.t])
        doldur(b, 0.7, 3)
        doldur(g, 4, 6)
        beklenen = b[0] >= m - 1e-9 and g[0] >= m - 1e-9
        if beklenen:
            b[0] = max(0.0, b[0] - m)
            g[0] = max(0.0, g[0] - m)
        assert h.izin(a, m) == beklenen


def test_performans_cok_anahtar():
    h, s = yeni(o=5, k=10, go=1e9, gk=1e9)
    rnd = random.Random(1)
    ok = 0
    for i in range(200_000):
        s.t += 0.0001
        ok += h.izin(rnd.randrange(10_000))
    assert ok > 150_000
