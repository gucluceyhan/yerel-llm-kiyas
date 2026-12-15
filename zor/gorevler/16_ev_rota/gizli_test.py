import random
from collections import deque

import pytest

from cozum import en_kisa_sure as eks


def test_ornek_kismi_sarj():
    assert eks(3, [(0, 1, 1, 3), (1, 2, 1, 10)], 0, 2, 10, 0, {0: 5, 1: 1}) == 27


def test_sarjsiz_yol():
    assert eks(3, [(0, 1, 5, 2), (1, 2, 5, 2)], 0, 2, 10, 10, {}) == 10


def test_ayni_dugum():
    assert eks(1, [], 0, 0, 0, 0, {}) == 0


def test_yol_yok():
    assert eks(3, [(0, 1, 1, 0)], 0, 2, 5, 5, {}) == -1


def test_yetersiz_enerji_istasyon_yok():
    assert eks(2, [(0, 1, 1, 6)], 0, 1, 10, 5, {}) == -1


def test_varista_sifir_kalabilir():
    assert eks(2, [(0, 1, 7, 5)], 0, 1, 10, 5, {}) == 7


def test_basit_sarj():
    assert eks(2, [(0, 1, 10, 8)], 0, 1, 10, 5, {0: 3}) == 19


def test_kapasite_asilamaz():
    assert eks(2, [(0, 1, 1, 12)], 0, 1, 10, 10, {0: 1}) == -1


def test_dusuk_enerjili_uzun_rota():
    yollar = [(0, 2, 5, 9), (0, 1, 4, 3), (1, 2, 4, 3)]
    assert eks(3, yollar, 0, 2, 10, 6, {}) == 8


def test_sarj_mi_dolasma_mi():
    yollar = [(0, 2, 5, 9), (0, 1, 4, 3), (1, 2, 4, 3)]
    assert eks(3, yollar, 0, 2, 10, 6, {0: 2}) == 8
    assert eks(3, yollar, 0, 2, 10, 6, {0: 1}) == 8
    yollar2 = [(0, 2, 5, 9), (0, 1, 6, 3), (1, 2, 6, 3)]
    assert eks(3, yollar2, 0, 2, 10, 6, {0: 1}) == 8


def test_paralel_kenarlar():
    assert eks(2, [(0, 1, 10, 0), (0, 1, 3, 4), (0, 1, 2, 9)], 0, 1, 10, 5, {}) == 3


def test_sifir_sureli_kenar():
    assert eks(3, [(0, 1, 0, 0), (1, 2, 0, 1)], 0, 2, 1, 1, {}) == 0


def test_istasyona_geri_donme():
    yollar = [(0, 1, 1, 1), (1, 0, 1, 0), (0, 2, 1, 10)]
    assert eks(3, yollar, 0, 2, 10, 2, {1: 1}) == 12


def test_hizli_istasyonu_bekle():
    # 0'da yavaş istasyon; 1'e gitmek için az şarj yeterli, 1 hızlı
    yollar = [(0, 1, 2, 2), (1, 2, 2, 20)]
    assert eks(3, yollar, 0, 2, 20, 0, {0: 10, 1: 1}) == 2 * 10 + 2 + 20 + 2


def test_iki_istasyon_parcali():
    # kapasite küçük: iki istasyonda da şarj gerekli
    yollar = [(0, 1, 1, 5), (1, 2, 1, 5)]
    assert eks(3, yollar, 0, 2, 5, 0, {0: 2, 1: 3}) == 5 * 2 + 1 + 5 * 3 + 1


def test_hedefte_istasyon_onemsiz():
    assert eks(2, [(0, 1, 4, 3)], 0, 1, 5, 3, {1: 1}) == 4


def test_yonlu():
    assert eks(2, [(1, 0, 1, 0)], 0, 1, 5, 5, {}) == -1


@pytest.mark.parametrize("args", [
    (0, [], 0, 0, 1, 0, {}),
    (2, [], 0, 2, 1, 0, {}),
    (2, [], -1, 1, 1, 0, {}),
    (2, [(0, 5, 1, 1)], 0, 1, 1, 0, {}),
    (2, [], 0, 1, -1, 0, {}),
    (2, [], 0, 1, 5, 6, {}),
    (2, [], 0, 1, 5, -1, {}),
    (2, [(0, 1, -1, 1)], 0, 1, 5, 5, {}),
    (2, [(0, 1, 1, -1)], 0, 1, 5, 5, {}),
    (2, [], 0, 1, 5, 5, {0: 0}),
    (2, [], 0, 1, 5, 5, {7: 1}),
])
def test_dogrulama(args):
    with pytest.raises(ValueError):
        eks(*args)


def _spfa(n, yollar, s, h, cap, c0, ist):
    W = cap + 1
    INF = float("inf")
    d = [INF] * (n * W)
    adj = [[] for _ in range(n)]
    for u, v, t, e in yollar:
        adj[u].append((v, t, e))
    d[s * W + c0] = 0
    q, inq = deque([(s, c0)]), {(s, c0)}
    while q:
        u, c = q.popleft()
        inq.discard((u, c))
        t = d[u * W + c]
        nxt = []
        if u in ist and c < cap:
            nxt.append((u, c + 1, t + ist[u]))
        for v, tt, e in adj[u]:
            if e <= c:
                nxt.append((v, c - e, t + tt))
        for v, cc, nt in nxt:
            if nt < d[v * W + cc]:
                d[v * W + cc] = nt
                if (v, cc) not in inq:
                    inq.add((v, cc))
                    q.append((v, cc))
    best = min(d[h * W:(h + 1) * W])
    return -1 if best == INF else best


@pytest.mark.parametrize("tohum", range(8))
def test_rastgele_kucuk(tohum):
    rnd = random.Random(tohum)
    for _ in range(25):
        n = rnd.randint(2, 7)
        cap = rnd.randint(0, 6)
        yollar = [(rnd.randrange(n), rnd.randrange(n), rnd.randint(0, 9), rnd.randint(0, cap + 1))
                  for _ in range(rnd.randint(1, 14))]
        ist = {d: rnd.randint(1, 5) for d in range(n) if rnd.random() < 0.35}
        c0 = rnd.randint(0, cap)
        s, h = rnd.randrange(n), rnd.randrange(n)
        beklenen = 0 if s == h else _spfa(n, yollar, s, h, cap, c0, ist)
        assert eks(n, yollar, s, h, cap, c0, ist) == beklenen


def _uret(tohum, n, m, cap):
    rnd = random.Random(tohum)
    yollar = [(i, i + 1, rnd.randint(1, 20), rnd.randint(0, cap // 6)) for i in range(n - 1)]
    while len(yollar) < m:
        yollar.append((rnd.randrange(n), rnd.randrange(n), rnd.randint(1, 60), rnd.randint(0, cap)))
    ist = {d: rnd.randint(1, 6) for d in rnd.sample(range(n), n // 8)}
    ist[0] = 3
    return yollar, ist


@pytest.mark.parametrize("tohum, n, m, cap, c0", [(1, 1000, 5000, 60, 10), (2, 1000, 5000, 60, 0),
                                                   (3, 800, 4000, 40, 40)])
def test_buyuk(tohum, n, m, cap, c0):
    yollar, ist = _uret(tohum, n, m, cap)
    assert eks(n, yollar, 0, n - 1, cap, c0, ist) == _spfa(n, yollar, 0, n - 1, cap, c0, ist)


def test_buyuk_ulasilamaz_tum_uzay():
    n, cap = 1000, 60
    yollar, ist = _uret(4, n, 5000, cap)
    yollar = [e for e in yollar if e[1] != n - 1] + [(n - 2, n - 1, 1, cap + 1)]
    assert eks(n, yollar, 0, n - 1, cap, 0, ist) == -1
