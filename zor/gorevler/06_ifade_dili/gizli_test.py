import pytest

from cozum import EvalError, ParseError, UnknownNameError, evaluate as ev


def _ayni(a, b):
    return type(a) is type(b) and a == b


# ---------- temel aritmetik ve öncelik ----------

@pytest.mark.parametrize("src, beklenen", [
    ("1 + 2 * 3", 7),
    ("(1 + 2) * 3", 9),
    ("10 - 4 - 3", 3),
    ("2 * 3 % 4", 2),
    ("7 % 3", 1),
    ("-7 % 3", 2),
    ("7 % -3", -2),
    ("2 ^ 10", 1024),
    ("2 ^ 3 ^ 2", 512),
    ("-2 ^ 2", -4),
    ("(-2) ^ 2", 4),
    ("2 ^ -1", 0.5),
    ("- - 3", 3),
    ("+4", 4),
    ("1.5 + 1.5", 3.0),
    ("  3   ", 3),
    ("max(1, 7, 3) - min(4, 2.5)", 4.5),
    ("abs(-3) + abs(2.5)", 5.5),
])
def test_aritmetik(src, beklenen):
    assert _ayni(ev(src), beklenen)


def test_bolme_her_zaman_float():
    assert _ayni(ev("6 / 3"), 2.0)
    assert _ayni(ev("7 / 2"), 3.5)


def test_tekli_ve_us_birlikte():
    assert ev("2 ^ -2 ^ 2") == 2 ** -4
    assert ev("-3 ^ 2 * 2") == -18


# ---------- mantıksal ----------

def test_ve_veya_bool_doner():
    assert _ayni(ev("2 && 3"), True)
    assert _ayni(ev("0 || 5"), True)
    assert _ayni(ev("0 || 0.0"), False)
    assert _ayni(ev("!0"), True)
    assert _ayni(ev("!!7"), True)


def test_oncelik_ve_veya():
    assert ev("true || false && false") is True
    assert ev("(true || false) && false") is False


def test_kisa_devre():
    assert ev("false && 1/0") is False
    assert ev("true || 1/0") is True
    assert ev("0 && bilinmeyen") is False


def test_uclu_tembel():
    assert ev("x > 3 ? 1/0 : 7", {"x": 2}) == 7
    assert ev("x > 3 ? 7 : yok", {"x": 5}) == 7


def test_uclu_sagdan_birlesir():
    src = "a ? 1 : b ? 2 : 3"
    assert ev(src, {"a": False, "b": True}) == 2
    assert ev(src, {"a": False, "b": False}) == 3
    assert ev(src, {"a": True, "b": False}) == 1


def test_uclu_en_dusuk_oncelik():
    assert ev("1 + 1 == 2 ? 10 : 20") == 10
    assert ev("0 || 0 ? 1 : 2") == 2


def test_uclu_ic_ice_orta():
    assert ev("true ? false ? 1 : 2 : 3") == 2


# ---------- karşılaştırma ----------

def test_zincir():
    assert ev("0 < x <= 10 && !hata", {"x": 5, "hata": False}) is True
    assert ev("1 < 3 < 2") is False
    assert ev("3 > 2 > 1") is True


def test_zincir_tembel():
    assert ev("1 > 2 > 1/0") is False


def test_esitlik_bool_sayi():
    assert ev("true == 1") is False
    assert ev("true != 1") is True
    assert ev("1 == 1.0") is True
    assert ev("false == false") is True
    assert ev("(1 < 2) == true") is True


# ---------- değişkenler ve fonksiyonlar ----------

def test_degiskenler():
    assert ev("a * b + c_1", {"a": 2, "b": 3.5, "c_1": 1}) == 8.0


def test_bilinmeyen_degisken():
    with pytest.raises(UnknownNameError):
        ev("a + 1")


def test_bilinmeyen_fonksiyon():
    with pytest.raises(UnknownNameError):
        ev("pow(2, 3)")


def test_fonksiyon_arguman_sayisi():
    with pytest.raises(EvalError):
        ev("abs(1, 2)")
    with pytest.raises(EvalError):
        ev("min()")


def test_env_gecersiz_tur():
    with pytest.raises(EvalError):
        ev("s + 1", {"s": "metin"})


# ---------- hatalar ----------

@pytest.mark.parametrize("src", ["1 / 0", "5 % 0", "0 ^ -1", "x / 0.0"])
def test_sifira_bolme(src):
    with pytest.raises(EvalError):
        ev(src, {"x": 1})


def test_tasma():
    with pytest.raises(EvalError):
        ev("10.0 ^ 400")


@pytest.mark.parametrize("src", ["true + 1", "-true", "1 < false", "max(1, true)", "abs(false)", "2 ^ true"])
def test_tur_hatalari(src):
    with pytest.raises(EvalError):
        ev(src)


@pytest.mark.parametrize("src", ["", "   ", "1 +", "(1 + 2", "1 + 2)", "1 2", "1 & 2", "a = 1", "1.", ".5",
                                 "1e3", "$", "1 ? 2", "f(1,)", "2 ** 3", "1..2"])
def test_ayristirma_hatalari(src):
    with pytest.raises(ParseError):
        ev(src)


def test_hata_hiyerarsisi():
    assert issubclass(ParseError, EvalError)
    assert issubclass(UnknownNameError, EvalError)


def test_derin_ic_ice():
    src = "(" * 100 + "1" + ")" * 100
    assert ev(src) == 1


def test_uzun_ifade():
    src = " + ".join(str(i) for i in range(5000))
    assert ev(src) == sum(range(5000))
