import pytest

from cozum import sayi_yaziya, tutar_yaziya


@pytest.mark.parametrize("n, beklenen", [
    (0, "sıfır"),
    (7, "yedi"),
    (10, "on"),
    (19, "on dokuz"),
    (100, "yüz"),
    (101, "yüz bir"),
    (110, "yüz on"),
    (999, "dokuz yüz doksan dokuz"),
    (1000, "bin"),
    (1001, "bin bir"),
    (1100, "bin yüz"),
    (1984, "bin dokuz yüz seksen dört"),
    (2000, "iki bin"),
    (11000, "on bir bin"),
    (101000, "yüz bir bin"),
    (1_000_000, "bir milyon"),
    (1_000_001, "bir milyon bir"),
    (1_001_000, "bir milyon bin"),
    (2_001_100, "iki milyon bin yüz"),
    (1_000_000_000, "bir milyar"),
    (10 ** 18, "bir kentilyon"),
])
def test_sayi(n, beklenen):
    assert sayi_yaziya(n) == beklenen


def test_negatif():
    assert sayi_yaziya(-15) == "eksi on beş"
    assert sayi_yaziya(-1000) == "eksi bin"


def test_en_buyuk():
    s = sayi_yaziya(10 ** 21 - 1)
    assert s.startswith("dokuz yüz doksan dokuz kentilyon dokuz yüz doksan dokuz katrilyon")
    assert s.endswith("dokuz yüz doksan dokuz")
    assert "  " not in s


def test_karmasik_bosluklar():
    s = sayi_yaziya(500_000_000_000_017)
    assert s == "beş yüz trilyon on yedi"


def test_aralik_disi():
    with pytest.raises(ValueError):
        sayi_yaziya(10 ** 21)
    with pytest.raises(ValueError):
        sayi_yaziya(-(10 ** 21))


def test_bool_typeerror():
    with pytest.raises(TypeError):
        sayi_yaziya(True)


def test_float_typeerror():
    with pytest.raises(TypeError):
        sayi_yaziya(3.0)


@pytest.mark.parametrize("girdi, beklenen", [
    ("1234,5", "bin iki yüz otuz dört lira elli kuruş"),
    ("12.5", "on iki lira elli kuruş"),
    ("12.05", "on iki lira beş kuruş"),
    ("7.00", "yedi lira"),
    ("7", "yedi lira"),
    ("0,05", "beş kuruş"),
    ("0", "sıfır lira"),
    ("0.0", "sıfır lira"),
    ("007", "yedi lira"),
    ("0.29", "yirmi dokuz kuruş"),
    ("1000000.01", "bir milyon lira bir kuruş"),
])
def test_tutar(girdi, beklenen):
    assert tutar_yaziya(girdi) == beklenen


def test_tutar_buyuk_hassasiyet():
    # float ile çözülürse kuruş kaybolur
    assert tutar_yaziya("90071992547409.99") == (
        "doksan trilyon yetmiş bir milyar dokuz yüz doksan iki milyon "
        "beş yüz kırk yedi bin dört yüz dokuz lira doksan dokuz kuruş")


@pytest.mark.parametrize("kotu", ["", "12.345", "-5", "+5", " 5", "5 ", "1.000,50", "1,000.5",
                                  "abc", "5.", ".5", "1e3", "١٢", "nan", "inf", "12,3,4"])
def test_tutar_gecersiz(kotu):
    with pytest.raises(ValueError):
        tutar_yaziya(kotu)


def test_tutar_aralik_disi():
    with pytest.raises(ValueError):
        tutar_yaziya("1" + "0" * 21)


def test_tutar_tur():
    with pytest.raises(TypeError):
        tutar_yaziya(12.5)
