import math
import random

import pytest

from cozum import enerji, esik_asimlari

NAN = float("nan")


def yakin(a, b):
    assert len(a) == len(b), (a, b)
    for (x1, y1), (x2, y2) in zip(a, b):
        assert x1 == pytest.approx(x2) and y1 == pytest.approx(y2), (a, b)


def test_ornek1():
    yakin(esik_asimlari([(0, 0), (10, 20), (20, 0)], esik=10), [(5, 15)])


def test_ornek2_bosluk():
    yakin(esik_asimlari([(0, 20), (10, 20), (100, 20), (110, 0)], 10, azami_bosluk=30), [(0, 10), (100, 105)])


def test_veri_sonunda_acik():
    yakin(esik_asimlari([(0, 0), (10, 20)], 10), [(5, 10)])


def test_veri_basinda_ustte():
    yakin(esik_asimlari([(3, 50), (7, 50), (11, 0)], 25), [(3, 9)])


def test_sirasiz_girdi():
    yakin(esik_asimlari([(20, 0), (0, 0), (10, 20)], 10), [(5, 15)])


def test_yineleme_son_gelen_gecerli():
    yakin(esik_asimlari([(0, 0), (10, 20), (20, 0), (10, 5)], 10), [])
    yakin(esik_asimlari([(0, 0), (10, 5), (20, 0), (10, 20)], 10), [(5, 15)])


def test_nan_yok_sayilir():
    yakin(esik_asimlari([(0, 0), (5, NAN), (10, 20), (20, 0)], 10), [(5, 15)])
    yakin(esik_asimlari([(0, 20), (5, NAN), (10, 20)], 10), [(0, 10)])


def test_nan_bosluk_olusturabilir():
    yakin(esik_asimlari([(0, 20), (5, NAN), (10, 20)], 10, azami_bosluk=6), [(0, 0), (10, 10)])


def test_tek_basina_ornek_sifir_uzunluk():
    yakin(esik_asimlari([(0, 0), (100, 50), (200, 0)], 10, azami_bosluk=10), [(100, 100)])


def test_tek_ornek():
    yakin(esik_asimlari([(5, 50)], 10), [(5, 5)])
    assert esik_asimlari([(5, 1)], 10) == []
    assert esik_asimlari([], 10) == []


def test_esige_esit_ust_sayilmaz():
    assert esik_asimlari([(0, 10), (10, 10)], 10) == []


def test_esige_dokunma_boler():
    yakin(esik_asimlari([(0, 20), (10, 10), (20, 20)], 10), [(0, 10), (10, 20)])


def test_esitten_yukari_kesisim_ornekte():
    yakin(esik_asimlari([(0, 10), (10, 30), (20, 10)], 10), [(0, 20)])


def test_bosluk_sinirda_bagli():
    yakin(esik_asimlari([(0, 0), (10, 20), (20, 0)], 10, azami_bosluk=10), [(5, 15)])


def test_bosluk_bagli_degil_baslangic_ornekte():
    yakin(esik_asimlari([(0, 0), (10, 20), (12, 20), (14, 0)], 10, azami_bosluk=5), [(10, 13)])


def test_ustten_bosluk_sonra_alta():
    yakin(esik_asimlari([(0, 20), (50, 0)], 10, azami_bosluk=10), [(0, 0)])


def test_en_kisa_filtre():
    ornek = [(0, 0), (10, 20), (20, 0), (30, 0), (31, 20), (32, 0)]
    yakin(esik_asimlari(ornek, 10), [(5, 15), (30.5, 31.5)])
    yakin(esik_asimlari(ornek, 10, en_kisa=5), [(5, 15)])
    yakin(esik_asimlari(ornek, 10, en_kisa=10), [(5, 15)])


def test_negatif_esik():
    yakin(esik_asimlari([(0, -10), (4, -2), (8, -10)], -6), [(2, 6)])


def test_birden_cok_donem_sirali():
    ornek = [(i, 20 if (i // 3) % 2 == 0 else 0) for i in range(12)]
    sonuc = esik_asimlari(ornek, 10)
    assert [a for a, _ in sonuc] == sorted(a for a, _ in sonuc)
    yakin(sonuc, [(0, 2.5), (5.5, 8.5)])


@pytest.mark.parametrize("kw", [dict(en_kisa=-1), dict(azami_bosluk=0), dict(azami_bosluk=-3)])
def test_gecersiz(kw):
    with pytest.raises(ValueError):
        esik_asimlari([(0, 1)], 0, **kw)


def test_enerji_ornek():
    assert enerji([(0, 0), (10, 20), (20, 0)]) == pytest.approx(200.0)


def test_enerji_bosluk():
    assert enerji([(0, 10), (10, 10), (100, 10), (101, 10)], azami_bosluk=20) == pytest.approx(110.0)


def test_enerji_yineleme_nan_sira():
    assert enerji([(10, 10), (0, 0), (5, NAN), (10, 0), (20, 0)]) == pytest.approx(0.0)
    assert enerji([(10, 0), (0, 0), (5, NAN), (10, 20), (20, 0)]) == pytest.approx(200.0)


def test_enerji_bos():
    assert enerji([]) == 0.0
    assert enerji([(1, 5)]) == 0.0
    with pytest.raises(ValueError):
        enerji([(0, 1)], azami_bosluk=0)


def test_buyuk_girdi():
    rnd = random.Random(8)
    ornek = []
    t = 0.0
    for _ in range(200_000):
        t += rnd.choice([1, 1, 1, 2, 50])
        ornek.append((t, rnd.uniform(0, 100)))
    rnd.shuffle(ornek)
    sonuc = esik_asimlari(ornek, 70, azami_bosluk=10)
    assert all(a <= b for a, b in sonuc)
    assert all(b1 <= a2 for (_, b1), (a2, _) in zip(sonuc, sonuc[1:]))
    e = enerji(ornek, azami_bosluk=10)
    assert 0 < e < 100 * t
