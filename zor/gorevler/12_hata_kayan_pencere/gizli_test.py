import random

import pytest

from cozum import KayanPencere


def test_bos():
    k = KayanPencere(10)
    assert k.adet() == 0
    assert k.ortalama() is None
    assert k.maksimum() is None
    assert k.minimum() is None


def test_temel():
    k = KayanPencere(10)
    k.ekle(1, 5)
    k.ekle(5, 7)
    k.ekle(8, 1)
    assert k.adet() == 3
    assert k.ortalama() == pytest.approx(13 / 3)
    assert k.maksimum() == 7
    assert k.minimum() == 1


def test_sinir_disarida():
    k = KayanPencere(10)
    k.ekle(0, 100)
    k.ekle(5, 7)
    k.ekle(10, 1)
    assert k.adet() == 2
    assert k.ortalama() == pytest.approx(4.0)
    assert k.maksimum() == 7
    assert k.minimum() == 1


def test_esit_deger_maksimum():
    k = KayanPencere(3)
    k.ekle(0, 5)
    k.ekle(1, 5)
    k.ekle(2, 1)
    k.ekle(3, 1)
    assert k.maksimum() == 5
    assert k.adet() == 3


def test_esit_deger_minimum():
    k = KayanPencere(3)
    k.ekle(0, -2)
    k.ekle(1, -2)
    k.ekle(2, 9)
    k.ekle(3, 9)
    assert k.minimum() == -2


def test_ilerlet_hepsini_dusurur():
    k = KayanPencere(5)
    k.ekle(0, 3)
    k.ekle(1, 9)
    k.ilerlet(100)
    assert k.adet() == 0
    assert k.ortalama() is None
    assert k.maksimum() is None
    assert k.minimum() is None


def test_ilerlet_kismi():
    k = KayanPencere(5)
    k.ekle(0, 9)
    k.ekle(2, 1)
    k.ekle(4, 4)
    k.ilerlet(6)
    assert k.adet() == 2
    assert k.maksimum() == 4
    assert k.minimum() == 1
    assert k.ortalama() == pytest.approx(2.5)


def test_ilerlet_sonra_ekle():
    k = KayanPencere(5)
    k.ekle(0, 9)
    k.ilerlet(10)
    k.ekle(10, 2)
    assert (k.adet(), k.maksimum(), k.minimum(), k.ortalama()) == (1, 2, 2, pytest.approx(2.0))


def test_ilerlet_ilk():
    k = KayanPencere(5)
    k.ilerlet(10)
    assert k.adet() == 0
    with pytest.raises(ValueError):
        k.ekle(9, 1)


def test_geri_zaman_ekle():
    k = KayanPencere(5)
    k.ekle(3, 1)
    with pytest.raises(ValueError):
        k.ekle(2.9, 1)


def test_geri_zaman_ilerlet():
    k = KayanPencere(5)
    k.ekle(3, 1)
    with pytest.raises(ValueError):
        k.ilerlet(2)


def test_esit_zaman_serbest():
    k = KayanPencere(1)
    k.ekle(3, 1)
    k.ekle(3, 2)
    k.ilerlet(3)
    assert k.adet() == 2
    k.ekle(4, 0)
    assert k.adet() == 1


@pytest.mark.parametrize("p", [0, -1, -0.5])
def test_gecersiz_pencere(p):
    with pytest.raises(ValueError):
        KayanPencere(p)


def test_kesirli_pencere():
    k = KayanPencere(0.5)
    k.ekle(0.0, 1)
    k.ekle(0.25, 2)
    k.ekle(0.5, 3)
    assert k.adet() == 2
    assert k.maksimum() == 3


def _kaba(orn, simdi, p):
    w = [v for t, v in orn if simdi - p < t <= simdi]
    if not w:
        return 0, None, None, None
    return len(w), sum(w) / len(w), max(w), min(w)


def test_rastgele_kaba_kuvvet():
    rnd = random.Random(2024)
    for p in (1, 2.5, 7):
        k = KayanPencere(p)
        orn = []
        simdi = 0.0
        for _ in range(1500):
            simdi += rnd.choice([0, 0, 0.5, 1, 1, 3])
            if rnd.random() < 0.8:
                v = rnd.randint(-5, 5)
                k.ekle(simdi, v)
                orn.append((simdi, v))
            else:
                k.ilerlet(simdi)
            n, ort, mx, mn = _kaba(orn, simdi, p)
            assert k.adet() == n
            assert k.maksimum() == mx
            assert k.minimum() == mn
            if ort is None:
                assert k.ortalama() is None
            else:
                assert k.ortalama() == pytest.approx(ort, rel=1e-9, abs=1e-9)


def test_performans_ekle():
    k = KayanPencere(100_000)
    rnd = random.Random(3)
    s = 0
    for i in range(300_000):
        k.ekle(i, rnd.random())
        s += k.maksimum() + k.minimum() + k.ortalama()
    assert k.adet() == 100_000


def test_performans_ilerlet():
    k = KayanPencere(50_000)
    rnd = random.Random(4)
    for i in range(0, 200_000, 2):
        k.ekle(i, rnd.random())
        k.ilerlet(i + 1)
        assert k.maksimum() is not None
    assert k.adet() == 25_000
