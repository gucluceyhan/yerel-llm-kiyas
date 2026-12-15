import copy
import random

import pytest

from cozum import DonguHatasi, EksikBagimlilik, derleme_asamalari as da


def test_ornek():
    g = {"uyg": ["kutu", "arac"], "kutu": ["arac"], "arac": [], "test": ["arac"], "belge": []}
    assert da(["uyg", "test"], g) == [["arac"], ["kutu", "test"], ["uyg"]]


def test_basit_zincir():
    assert da(["c"], {"c": ["b"], "b": ["a"], "a": []}) == [["a"], ["b"], ["c"]]


def test_paralel_ve_sirali():
    g = {"a": [], "b": [], "c": ["b", "a"], "d": ["a"]}
    assert da(["d", "c"], g) == [["a", "b"], ["c", "d"]]


def test_en_uzun_yol():
    g = {"a": [], "b": ["a"], "c": ["b"], "d": ["a", "c"]}
    assert da(["d"], g) == [["a"], ["b"], ["c"], ["d"]]


def test_yalniz_erisilen():
    g = {"a": [], "x": [], "y": ["x"]}
    assert da(["a"], g) == [["a"]]


def test_bos_hedef():
    assert da([], {"a": []}) == []


def test_tekrarlar():
    g = {"a": [], "b": ["a", "a"]}
    assert da(["b", "b", "a"], g) == [["a"], ["b"]]


def test_buyuk_kucuk_harf_sirasi():
    g = {"B": [], "a": [], "C": []}
    assert da(["a", "C", "B"], g) == [["B", "C", "a"]]


def test_kendine_bagimli():
    with pytest.raises(DonguHatasi) as e:
        da(["a"], {"a": ["a"]})
    assert e.value.dongu == ["a"]


def test_dongu_uclu():
    with pytest.raises(DonguHatasi) as e:
        da(["b"], {"a": ["b"], "b": ["c"], "c": ["a"]})
    assert e.value.dongu == ["a", "b", "c"]


def test_dongu_yon():
    with pytest.raises(DonguHatasi) as e:
        da(["z"], {"z": ["y"], "y": ["x"], "x": ["z"]})
    assert e.value.dongu == ["x", "z", "y"]


def test_dongu_kuyruklu():
    g = {"bas": ["k1"], "k1": ["m"], "m": ["n"], "n": ["p"], "p": ["m"], "q": []}
    with pytest.raises(DonguHatasi) as e:
        da(["bas"], g)
    assert e.value.dongu == ["m", "n", "p"]


def test_dongu_gecerli_mi():
    rnd = random.Random(3)
    adlar = [f"d{i:03d}" for i in range(300)]
    g = {a: [] for a in adlar}
    for i in range(1, 300):
        for _ in range(2):
            g[adlar[i]].append(adlar[rnd.randrange(i)])
    g["d010"].append("d250")  # d250'den d010'a giden yol olduğu için tek döngü oluşur
    with pytest.raises(DonguHatasi) as e:
        da(adlar, g)
    d = e.value.dongu
    assert d[0] == min(d)
    assert len(set(d)) == len(d)
    for x, y in zip(d, d[1:] + d[:1]):
        assert y in g[x]


def test_erisilemeyen_dongu_sorun_degil():
    g = {"a": [], "x": ["y"], "y": ["x"]}
    assert da(["a"], g) == [["a"]]


def test_eksik_bagimlilik():
    with pytest.raises(EksikBagimlilik):
        da(["a"], {"a": ["yok"]})


def test_eksik_hedef():
    with pytest.raises(EksikBagimlilik):
        da(["yok"], {"a": []})


def test_erisilemeyen_eksik_sorun_degil():
    assert da(["a"], {"a": [], "b": ["yok"]}) == [["a"]]


def test_dongu_ozelligi_liste():
    with pytest.raises(DonguHatasi) as e:
        da(["q"], {"q": ["r"], "r": ["q"]})
    assert isinstance(e.value.dongu, list)
    assert e.value.dongu == ["q", "r"]


def test_girdi_degismez():
    g = {"a": [], "b": ["a"], "c": ["b", "a"]}
    h = ["c"]
    g2, h2 = copy.deepcopy(g), list(h)
    da(h, g)
    assert g == g2 and h == h2


def test_derin_zincir():
    n = 200_000
    g = {f"n{i}": ([f"n{i - 1}"] if i else []) for i in range(n)}
    s = da([f"n{n - 1}"], g)
    assert len(s) == n
    assert s[0] == ["n0"] and s[-1] == [f"n{n - 1}"]


def test_derin_dongu():
    n = 100_000
    g = {f"n{i:06d}": [f"n{(i - 1) % n:06d}"] for i in range(n)}
    with pytest.raises(DonguHatasi) as e:
        da(["n050000"], g)
    d = e.value.dongu
    assert len(d) == n
    assert d[0] == "n000000"
    assert d[1] == f"n{n - 1:06d}"


def test_genis():
    g = {"kok": []}
    for i in range(50_000):
        g[f"y{i}"] = ["kok"]
    s = da([f"y{i}" for i in range(50_000)], g)
    assert s[0] == ["kok"] and len(s[1]) == 50_000 and s[1] == sorted(s[1])


def test_rastgele_dag_gecerlilik():
    rnd = random.Random(77)
    n = 3000
    adlar = [f"m{i}" for i in range(n)]
    g = {a: [adlar[rnd.randrange(i)] for _ in range(rnd.randint(0, 3))] if i else [] for i, a in enumerate(adlar)}
    hedefler = rnd.sample(adlar, 50)
    s = da(hedefler, g)
    yer = {}
    for i, asama in enumerate(s):
        assert asama == sorted(asama)
        for x in asama:
            assert x not in yer
            yer[x] = i
    # erişilebilirlik
    eris, yig = set(), list(hedefler)
    while yig:
        x = yig.pop()
        if x not in eris:
            eris.add(x)
            yig.extend(g[x])
    assert set(yer) == eris
    for x, i in yer.items():
        assert i == (1 + max((yer[d] for d in g[x]), default=-1))
