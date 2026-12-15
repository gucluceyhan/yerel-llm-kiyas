import random

import pytest

from cozum import TTLCache


class Saat:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def yeni(cap=3, ttl=10.0):
    s = Saat()
    return TTLCache(cap, ttl, clock=s), s


def test_ornek():
    c, s = yeni(2, 10)
    c.set("a", 1)
    c.set("b", 2, ttl=1)
    s.t = 1.0
    c.set("c", 3)
    assert c.keys() == ["a", "c"]


def test_temel_get_set():
    c, s = yeni()
    c.set("x", 42)
    assert c.get("x") == 42
    assert c.get("y") is None
    assert c.get("y", "yok") == "yok"


def test_sona_erme_sinirda():
    c, s = yeni(ttl=5)
    c.set("a", 1)
    s.t = 4.999
    assert c.get("a") == 1
    s.t = 5.0
    assert c.get("a") is None
    assert "a" not in c
    assert len(c) == 0


def test_get_sureyi_uzatmaz():
    c, s = yeni(ttl=5)
    c.set("a", 1)
    s.t = 4
    c.get("a")
    s.t = 5
    assert c.get("a", "yok") == "yok"


def test_set_sureyi_yeniler():
    c, s = yeni(ttl=5)
    c.set("a", 1)
    s.t = 4
    c.set("a", 2)
    s.t = 8
    assert c.get("a") == 2


def test_lru_tahliye():
    c, s = yeni(cap=2)
    c.set("a", 1)
    c.set("b", 2)
    c.get("a")
    c.set("c", 3)
    assert c.keys() == ["a", "c"]


def test_guncelleme_tahliye_yapmaz():
    c, s = yeni(cap=2)
    c.set("a", 1)
    c.set("b", 2)
    c.set("a", 9)
    assert c.keys() == ["b", "a"]
    assert c.get("a") == 9


def test_once_suresi_dolanlar_atilir():
    c, s = yeni(cap=3)
    c.set("a", 1)            # LRU, canlı
    c.set("b", 2, ttl=1)
    c.set("c", 3, ttl=1)
    s.t = 2
    c.set("d", 4)
    c.set("e", 5)
    assert c.keys() == ["a", "d", "e"]


def test_contains_yakinligi_degistirmez():
    c, s = yeni(cap=2)
    c.set("a", 1)
    c.set("b", 2)
    assert "a" in c
    c.set("c", 3)
    assert c.keys() == ["b", "c"]


def test_keys_yakinligi_degistirmez():
    c, s = yeni(cap=2)
    c.set("a", 1)
    c.set("b", 2)
    c.keys()
    c.set("c", 3)
    assert "a" not in c


def test_basarisiz_get_yakinlik_yok():
    c, s = yeni(cap=2)
    c.set("a", 1)
    c.set("b", 2)
    c.get("zz")
    assert c.keys() == ["a", "b"]


def test_len_canli_sayar():
    c, s = yeni(cap=5)
    c.set("a", 1, ttl=1)
    c.set("b", 2, ttl=3)
    c.set("c", 3)
    assert len(c) == 3
    s.t = 1
    assert len(c) == 2
    s.t = 3
    assert len(c) == 1


def test_delete():
    c, s = yeni()
    c.set("a", 1, ttl=1)
    c.set("b", 2)
    assert c.delete("b") is True
    assert c.delete("b") is False
    s.t = 1
    assert c.delete("a") is False
    assert len(c) == 0


def test_none_deger_saklanabilir():
    c, s = yeni()
    c.set("a", None)
    assert "a" in c
    assert c.get("a", "yok") is None


def test_ttl_float_kucuk():
    c, s = yeni()
    c.set("a", 1, ttl=0.25)
    s.t = 0.2
    assert c.get("a") == 1
    s.t = 0.25
    assert c.get("a") is None


@pytest.mark.parametrize("cap, ttl", [(0, 1), (-1, 1), (1, 0), (1, -5)])
def test_gecersiz_kurucu(cap, ttl):
    with pytest.raises(ValueError):
        TTLCache(cap, ttl, clock=Saat())


def test_gecersiz_ttl_set():
    c, s = yeni()
    with pytest.raises(ValueError):
        c.set("a", 1, ttl=0)
    with pytest.raises(ValueError):
        c.set("a", 1, ttl=-1)


def test_suresi_dolmus_yeniden_eklenir():
    c, s = yeni(cap=2, ttl=1)
    c.set("a", 1)
    c.set("b", 2, ttl=100)
    s.t = 5
    c.set("a", 3)
    c.set("c", 4)
    # kapasite 2: canlı b (LRU) atılır
    assert c.keys() == ["a", "c"]


def test_model_karsilastirma_rastgele():
    rnd = random.Random(99)
    c, s = yeni(cap=8, ttl=5)
    model = {}  # key -> [value, exp, last_use]
    tick = 0
    for _ in range(4000):
        s.t += rnd.choice([0, 0, 0.5, 1, 2])
        tick += 1
        for k in [k for k, e in model.items() if s.t >= e[1]]:
            del model[k]
        op = rnd.random()
        k = rnd.randint(0, 14)
        if op < 0.5:
            ttl = rnd.choice([None, 1, 3, 10])
            if k not in model and len(model) >= 8:
                lru = min(model, key=lambda x: model[x][2])
                del model[lru]
            model[k] = [op, s.t + (ttl or 5), tick]
            c.set(k, op, ttl=ttl)
        elif op < 0.85:
            beklenen = model[k][0] if k in model else "yok"
            if k in model:
                model[k][2] = tick
            assert c.get(k, "yok") == beklenen
        else:
            assert c.delete(k) == (k in model)
            model.pop(k, None)
        assert len(c) == len(model)
    assert c.keys() == sorted(model, key=lambda x: model[x][2])


def test_performans():
    c, s = yeni(cap=50_000, ttl=1000)
    toplam = 0
    for i in range(200_000):
        s.t += 0.01
        c.set(i % 120_000, i)
        toplam += len(c)
        if i % 3 == 0:
            c.get((i * 7) % 120_000)
    assert len(c) == 50_000
    assert toplam > 0
