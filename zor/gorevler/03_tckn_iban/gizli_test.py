import pytest

from cozum import iban_bicimle, iban_gecerli, iban_olustur, tckn_gecerli, tckn_tamamla


def _mod97(s):
    t = s[4:] + s[:4]
    return int("".join(str(int(c, 36)) for c in t)) % 97


# ---------- TCKN ----------

def test_tckn_ornek():
    assert tckn_gecerli("10000000146") is True
    assert tckn_tamamla("100000001") == "10000000146"


def test_tckn_tamamla_gidis_donus():
    for ilk in ["123456789", "987654321", "111111111", "900000000", "135792468"]:
        t = tckn_tamamla(ilk)
        assert len(t) == 11 and t.startswith(ilk)
        assert tckn_gecerli(t)


def test_tckn_d10_negatif_mod():
    # tek haneler toplamı * 7 çift haneler toplamından küçük -> negatif ara sonuç
    t = tckn_tamamla("109090909")
    assert tckn_gecerli(t)
    d = [int(c) for c in t]
    assert d[9] == ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10


def test_tckn_bozuk_kontrol_hanesi():
    t = tckn_tamamla("123456789")
    bozuk = t[:10] + str((int(t[10]) + 1) % 10)
    assert tckn_gecerli(bozuk) is False
    bozuk2 = t[:9] + str((int(t[9]) + 1) % 10) + t[10]
    assert tckn_gecerli(bozuk2) is False


def test_tckn_ilk_hane_sifir():
    # 0 ile başlayan ama kontrol haneleri tutan numara
    d = [0, 1, 2, 3, 4, 5, 6, 7, 8]
    d10 = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    d11 = (sum(d) + d10) % 10
    s = "".join(map(str, d)) + str(d10) + str(d11)
    assert tckn_gecerli(s) is False


@pytest.mark.parametrize("kotu", ["", "1000000014", "100000001466", "1000000014a", " 10000000146",
                                  "1000000014٦", "10000000146\n", "²0000000146"])
def test_tckn_bicim(kotu):
    assert tckn_gecerli(kotu) is False


def test_tckn_unicode_rakam():
    # '٤' (Arapça-Hint 4) str.isdigit() için True'dur ama geçersiz sayılmalı
    gecerli = "10000000146"
    s = gecerli[:-1] + "٦"  # ٦ = 6
    assert tckn_gecerli(s) is False


def test_tckn_str_olmayan():
    assert tckn_gecerli(10000000146) is False
    assert tckn_gecerli(None) is False


@pytest.mark.parametrize("kotu", ["12345678", "1234567890", "012345678", "12345678x"])
def test_tckn_tamamla_gecersiz(kotu):
    with pytest.raises(ValueError):
        tckn_tamamla(kotu)


# ---------- IBAN ----------

def test_iban_olustur_yapi_ve_gecerlilik():
    i = iban_olustur("00061", "1234")
    assert len(i) == 26
    assert i.startswith("TR")
    assert i[4:9] == "00061"
    assert i[9] == "0"
    assert i[10:] == "0000000000001234"
    assert _mod97(i) == 1
    assert iban_gecerli(i)


def test_iban_olustur_kontrol_hanesi_iki_basamak():
    # Kontrol hanesi tek basamaklı çıkan bir hesap bulunana kadar dene
    bulundu = False
    for n in range(1, 400):
        i = iban_olustur("00010", str(n))
        assert len(i) == 26, i
        assert _mod97(i) == 1
        if i[2] == "0":
            bulundu = True
    assert bulundu


def test_iban_olustur_harfli_hesap_kucuk_harf():
    i = iban_olustur("12345", "ab12")
    assert i.endswith("000000000000AB12")
    assert _mod97(i) == 1


@pytest.mark.parametrize("b, h", [("1234", "1"), ("123456", "1"), ("12a45", "1"), ("12345", ""),
                                  ("12345", "1" * 17), ("12345", "12-34"), ("12345", "ış"),
                                  ("12345", "12 34")])
def test_iban_olustur_gecersiz(b, h):
    with pytest.raises(ValueError):
        iban_olustur(b, h)


def test_iban_gecerli_bosluklu_kucuk_harf():
    i = iban_olustur("00099", "XY9")
    gruplu = " ".join(i[k:k + 4] for k in range(0, 26, 4)).lower()
    assert iban_gecerli(gruplu)
    assert iban_gecerli("  " + i + " ")


def test_iban_gecerli_yanlis_kontrol():
    i = iban_olustur("00099", "5555")
    kk = int(i[2:4])
    bozuk = i[:2] + f"{(kk + 1) % 100:02d}" + i[4:]
    assert iban_gecerli(bozuk) is False


def test_iban_rezerv_hane_sifir_olmali():
    # mod-97 tutan ama rezerv hanesi 1 olan IBAN üret
    bban = "00061" + "1" + "0000000000001234"
    kk = 98 - _mod97("TR00" + bban)
    i = f"TR{kk:02d}{bban}"
    assert _mod97(i) == 1
    assert iban_gecerli(i) is False


def test_iban_baska_ulke():
    # mod-97 tutan bir DE IBAN'ı (uzunluk farklı) ve TR yerine XX
    bban = "00061" + "0" + "0000000000001234"
    kk = 98 - _mod97("XX00" + bban)
    i = f"XX{kk:02d}{bban}"
    assert _mod97(i) == 1
    assert iban_gecerli(i) is False


def test_iban_banka_kodunda_harf():
    bban = "0A061" + "0" + "0000000000001234"
    kk = 98 - _mod97("TR00" + bban)
    i = f"TR{kk:02d}{bban}"
    assert _mod97(i) == 1
    assert iban_gecerli(i) is False


def test_iban_tab_yok_sayilmaz():
    i = iban_olustur("00061", "77")
    assert iban_gecerli(i[:8] + "\t" + i[8:]) is False


def test_iban_str_olmayan_ve_bos():
    assert iban_gecerli(None) is False
    assert iban_gecerli("") is False
    assert iban_gecerli(12345) is False


def test_iban_bicimle():
    i = iban_olustur("00061", "ab12")
    b = iban_bicimle(i.lower())
    assert b == " ".join(i[k:k + 4] for k in range(0, 26, 4))
    assert b.split(" ")[-1] == i[24:]
    assert len(b.split(" ")) == 7


def test_iban_bicimle_gecersiz():
    with pytest.raises(ValueError):
        iban_bicimle("TR00 0000")
