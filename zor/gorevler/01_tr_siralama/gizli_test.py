import random

import pytest

from cozum import tr_lower, tr_sort, tr_title, tr_upper


# ---------- tr_lower / tr_upper ----------

def test_lower_noktali_noktasiz():
    assert tr_lower("I") == "ı"
    assert tr_lower("İ") == "i"


def test_lower_istanbul_birlestirici_nokta_yok():
    assert tr_lower("İSTANBUL") == "istanbul"
    assert len(tr_lower("İSTANBUL")) == 8


def test_lower_igdir():
    assert tr_lower("IĞDIR ÇÖŞÜ") == "ığdır çöşü"


def test_upper_temel():
    assert tr_upper("istanbul") == "İSTANBUL"
    assert tr_upper("ılık") == "ILIK"
    assert tr_upper("çiğdem ışık") == "ÇİĞDEM IŞIK"


def test_upper_diger_karakterler_python_davranisi():
    assert tr_upper("straße") == "STRASSE"
    assert tr_upper("ağaç 123!") == "AĞAÇ 123!"


def test_lower_upper_bos():
    assert tr_lower("") == ""
    assert tr_upper("") == ""


def test_lower_upper_gidis_donus():
    s = "ılık İnce ırmak Işık"
    assert tr_lower(tr_upper(s)) == tr_lower(s)


# ---------- tr_title ----------

def test_title_ornek():
    assert tr_title("ışık  ılık-İNCE yol") == "Işık  Ilık-İnce Yol"


def test_title_kesme_isareti():
    assert tr_title("istanbul'DA") == "İstanbul'da"


def test_title_bosluk_korunur():
    assert tr_title("  izmir\tIĞDIR\n") == "  İzmir\tIğdır\n"


def test_title_tireler():
    assert tr_title("--ali-veli") == "--Ali-Veli"


def test_title_rakamla_baslayan():
    assert tr_title("3ılık İSİM") == "3ılık İsim"


# ---------- tr_sort ----------

def test_sort_ornek1():
    assert tr_sort(["şeker", "su", "sıra", "sinek", "çay", "cam", "ceviz"]) == [
        "cam", "ceviz", "çay", "sıra", "sinek", "su", "şeker"]


def test_sort_ornek2_buyuk_kucuk():
    assert tr_sort(["İnci", "ılık", "Irmak", "ilik", "ırmak"]) == [
        "ılık", "ırmak", "Irmak", "ilik", "İnci"]


def test_sort_qwx():
    giris = ["zeytin", "xenon", "yel", "quark", "web", "pazar", "rüzgar", "vapur"]
    assert tr_sort(giris) == ["pazar", "quark", "rüzgar", "vapur", "web", "xenon", "yel", "zeytin"]


def test_sort_rakam_ve_noktalama():
    assert tr_sort(["b", "2a", "10", "-x", "a", " a"]) == [" a", "-x", "10", "2a", "a", "b"]


def test_sort_onek():
    assert tr_sort(["abc", "ab", "a", ""]) == ["", "a", "ab", "abc"]


def test_sort_sapka():
    assert tr_sort(["halt", "Hala", "hâlâ", "hala"]) == ["hala", "hâlâ", "Hala", "halt"]


def test_sort_sapka_birincil_esit():
    # 'kâr' birincil olarak 'kar' ile eşit, 'karşı'dan önce gelir
    assert tr_sort(["karşı", "kâr", "kar"]) == ["kar", "kâr", "karşı"]


def test_sort_listede_olmayan_harf_en_once():
    assert tr_sort(["a", "é", "z"]) == ["é", "a", "z"]


def test_sort_ikincil_ilk_fark_konumu():
    # İlk büyük/küçük farkı 2. harfte: 'aB' vs 'ab' -> 'ab' önce; 'Ab' ilk harfte büyük
    assert tr_sort(["Ab", "aB", "ab"]) == ["ab", "aB", "Ab"]


def test_sort_kararlilik():
    a, b = "elma", "elma"
    giris = [a, "armut", b]
    sonuc = tr_sort(giris)
    assert sonuc == ["armut", "elma", "elma"]


def test_sort_reverse():
    assert tr_sort(["ç", "c", "d"], reverse=True) == ["d", "ç", "c"]


def test_sort_reverse_ikincil():
    assert tr_sort(["ırmak", "Irmak"], reverse=True) == ["Irmak", "ırmak"]


def test_sort_girdiyi_degistirmez():
    giris = ["z", "a"]
    kopya = list(giris)
    sonuc = tr_sort(giris)
    assert giris == kopya
    assert sonuc is not giris


def test_sort_bos():
    assert tr_sort([]) == []


def test_sort_buyuk_I_noktasiz_gibi():
    assert tr_sort(["İ", "I", "h", "j"]) == ["h", "I", "İ", "j"]


_ALFA = "abcçdefgğhıijklmnoöpqrsştuüvwxyz"


def _anahtar(w):
    def low(c):
        return "ı" if c == "I" else "i" if c == "İ" else c.lower()
    p, k, s = [], [], []
    for c in w:
        l = low(c)
        b = {"â": "a", "î": "i", "û": "u"}.get(l, l)
        if b in _ALFA:
            p.append((2, _ALFA.index(b)))
        elif "0" <= b <= "9" and len(b) == 1:
            p.append((1, ord(b)))
        else:
            p.append((0, ord(c)))
        k.append(int(c != l))
        s.append(int(l in "âîû"))
    return (p, k, s)


def test_sort_buyuk_girdi_performans():
    rnd = random.Random(1923)
    harfler = "abcçdefgğhıijklmnoöprsştuüvyzABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZâîû0123 -"
    kelimeler = ["".join(rnd.choice(harfler) for _ in range(rnd.randint(1, 8))) for _ in range(200_000)]
    sonuc = tr_sort(kelimeler)
    assert len(sonuc) == len(kelimeler)
    assert sorted(sonuc) == sorted(kelimeler)
    beklenen = sorted(kelimeler, key=_anahtar)
    assert sonuc == beklenen
