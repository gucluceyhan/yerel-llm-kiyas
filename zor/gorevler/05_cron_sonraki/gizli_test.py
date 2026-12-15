from datetime import datetime, timezone

import pytest

from cozum import sonraki_calismalar as sc

D = datetime


def test_ornek_15dk():
    assert sc("*/15 * * * *", D(2026, 1, 1, 10, 7, 30), 3) == [
        D(2026, 1, 1, 10, 15), D(2026, 1, 1, 10, 30), D(2026, 1, 1, 10, 45)]


def test_tam_eslesme_haric():
    assert sc("0 12 * * *", D(2026, 1, 1, 12, 0), 2) == [D(2026, 1, 2, 12), D(2026, 1, 3, 12)]


def test_saniyeli_baslangic():
    assert sc("* * * * *", D(2026, 1, 1, 12, 0, 59, 999999), 2) == [D(2026, 1, 1, 12, 1), D(2026, 1, 1, 12, 2)]


def test_saat_gecisi_ay_yil():
    assert sc("0 0 1 * *", D(2026, 12, 15), 2) == [D(2027, 1, 1), D(2027, 2, 1)]


def test_veya_kurali():
    assert sc("0 0 13 * FRI", D(2026, 1, 1), 5) == [
        D(2026, 1, 2), D(2026, 1, 9), D(2026, 1, 13), D(2026, 1, 16), D(2026, 1, 23)]


def test_yildizla_baslayan_ve_kurali():
    assert sc("0 0 */2 * MON", D(2026, 1, 1), 4) == [
        D(2026, 1, 5), D(2026, 1, 19), D(2026, 2, 9), D(2026, 2, 23)]


def test_hafta_ici():
    sonuc = sc("30 8 * * 1-5", D(2026, 1, 2, 9), 3)  # Cuma 09:00
    assert sonuc == [D(2026, 1, 5, 8, 30), D(2026, 1, 6, 8, 30), D(2026, 1, 7, 8, 30)]


def test_pazar_yedi():
    assert sc("30 6 * * 7", D(2026, 1, 1), 2) == [D(2026, 1, 4, 6, 30), D(2026, 1, 11, 6, 30)]


def test_bes_yedi_araligi():
    assert sc("0 0 * * 5-7", D(2026, 1, 1), 4) == [D(2026, 1, 2), D(2026, 1, 3), D(2026, 1, 4), D(2026, 1, 9)]


def test_adlar_harf_duyarsiz():
    sonuc = sc("0 9 * jan-Mar mon,WED", D(2026, 4, 1), 3)
    assert sonuc == [D(2027, 1, 4, 9), D(2027, 1, 6, 9), D(2027, 1, 11, 9)]


def test_aralik_adim():
    assert sc("10-50/20 3 * * *", D(2026, 5, 5), 4) == [
        D(2026, 5, 5, 3, 10), D(2026, 5, 5, 3, 30), D(2026, 5, 5, 3, 50), D(2026, 5, 6, 3, 10)]


def test_baslangic_adim():
    assert sc("5/20 * * * *", D(2026, 5, 5, 0, 0), 4) == [
        D(2026, 5, 5, 0, 5), D(2026, 5, 5, 0, 25), D(2026, 5, 5, 0, 45), D(2026, 5, 5, 1, 5)]


def test_liste_karisik():
    assert sc("0 1,22-23 * * *", D(2026, 5, 5, 2), 3) == [D(2026, 5, 5, 22), D(2026, 5, 5, 23), D(2026, 5, 6, 1)]


def test_bosluklar():
    assert sc("  0   12 *  * *  ", D(2026, 1, 1), 1) == [D(2026, 1, 1, 12)]


def test_subat_29():
    assert sc("0 0 29 2 *", D(2026, 3, 1), 2) == [D(2028, 2, 29), D(2032, 2, 29)]


def test_subat_29_yuzyil():
    assert sc("0 0 29 2 *", D(2096, 3, 1), 1) == [D(2104, 2, 29)]


def test_imkansiz_tarih():
    with pytest.raises(ValueError):
        sc("0 0 30 2 *", D(2026, 1, 1), 1)
    with pytest.raises(ValueError):
        sc("0 0 31 4,6,9,11 *", D(2026, 1, 1), 1)


def test_imkansiz_ama_veya_ile_mumkun():
    assert sc("0 0 30 2 MON", D(2026, 2, 1), 2) == [D(2026, 2, 2), D(2026, 2, 9)]


def test_performans_yillik():
    sonuc = sc("59 23 31 12 *", D(2026, 1, 1), 15)
    assert sonuc[0] == D(2026, 12, 31, 23, 59)
    assert sonuc[-1] == D(2040, 12, 31, 23, 59)


def test_performans_artik_gun():
    sonuc = sc("0 0 29 2 *", D(2000, 3, 1), 20)
    assert sonuc[0] == D(2004, 2, 29)
    assert sonuc[-1] == D(2080, 2, 29)


def test_adet_sifir_ve_negatif():
    assert sc("* * * * *", D(2026, 1, 1), 0) == []
    with pytest.raises(ValueError):
        sc("* * * * *", D(2026, 1, 1), -1)


def test_tz_li_baslangic():
    with pytest.raises(ValueError):
        sc("* * * * *", D(2026, 1, 1, tzinfo=timezone.utc), 1)


@pytest.mark.parametrize("ifade", [
    "60 * * * *", "* 24 * * *", "* * 0 * *", "* * 32 * *", "* * * 13 *", "* * * 0 *",
    "* * * * 8", "5-1 * * * *", "*/0 * * * *", "* * * *", "* * * * * *", "a * * * *",
    "1,,2 * * * *", "* * * * MON-", "1-2-3 * * * *", "* * * FOO *", "* * * * FRI-SUN",
    "-1 * * * *", "*/x * * * *", "* * MON * *",
])
def test_gecersiz(ifade):
    with pytest.raises(ValueError):
        sc(ifade, D(2026, 1, 1), 1)
