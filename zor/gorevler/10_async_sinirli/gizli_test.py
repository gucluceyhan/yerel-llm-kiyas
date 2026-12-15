import asyncio
import time

import pytest

from cozum import Sonuc, sinirli_calistir


def run(coro):
    return asyncio.run(coro)


def test_ornek():
    async def is_(n):
        await asyncio.sleep(0.01 * n)
        return n * n

    s = run(sinirli_calistir([lambda n=n: is_(n) for n in range(5)], limit=2))
    assert [x.deger for x in s] == [0, 1, 4, 9, 16]
    assert all(x.durum == "tamam" for x in s)


def test_bos():
    assert run(sinirli_calistir([], limit=3)) == []


def test_sira_korunur_ters_sureler():
    async def is_(n):
        await asyncio.sleep(0.005 * (10 - n))
        return n

    s = run(sinirli_calistir([lambda n=n: is_(n) for n in range(10)], limit=10))
    assert [x.deger for x in s] == list(range(10))


def test_limit_asilmaz_ve_kullanilir():
    durum = {"simdi": 0, "en_cok": 0}

    async def is_():
        durum["simdi"] += 1
        durum["en_cok"] = max(durum["en_cok"], durum["simdi"])
        await asyncio.sleep(0.02)
        durum["simdi"] -= 1
        return 1

    t0 = time.monotonic()
    s = run(sinirli_calistir([is_ for _ in range(20)], limit=4))
    gecen = time.monotonic() - t0
    assert durum["en_cok"] == 4
    assert all(x.durum == "tamam" for x in s)
    assert gecen < 0.3


def test_dalga_yok_bosalan_yuva_hemen_dolar():
    # limit 2: uzun iş (1.0) + 8 kısa iş (0.1). Doğrusu ~1.0 sn; dalga beklenirse ~1.4 sn.
    async def uyu(t):
        await asyncio.sleep(t)
        return t

    isler = [lambda: uyu(1.0)] + [lambda: uyu(0.1) for _ in range(8)]
    t0 = time.monotonic()
    s = run(sinirli_calistir(isler, limit=2))
    gecen = time.monotonic() - t0
    assert all(x.durum == "tamam" for x in s)
    assert gecen < 1.2


def test_tembel_fabrika():
    cagrilan = []

    def fabrika(i):
        def f():
            cagrilan.append(i)

            async def is_():
                await asyncio.sleep(0.01)
                return list(cagrilan)
            return is_()
        return f

    s = run(sinirli_calistir([fabrika(i) for i in range(4)], limit=1))
    assert [x.deger for x in s] == [[0], [0, 1], [0, 1, 2], [0, 1, 2, 3]]


def test_limit_bir_sirali():
    olaylar = []

    async def is_(i):
        olaylar.append(("bas", i))
        await asyncio.sleep(0.005)
        olaylar.append(("son", i))

    run(sinirli_calistir([lambda i=i: is_(i) for i in range(4)], limit=1))
    assert olaylar == [(e, i) for i in range(4) for e in ("bas", "son")]


def test_hata_izole():
    async def iyi():
        await asyncio.sleep(0.01)
        return "ok"

    async def kotu():
        await asyncio.sleep(0.005)
        raise KeyError("x")

    s = run(sinirli_calistir([iyi, kotu, iyi], limit=2))
    assert [x.durum for x in s] == ["tamam", "hata", "tamam"]
    assert isinstance(s[1].hata, KeyError)
    assert s[0].deger == "ok"


def test_fabrika_hatasi_yuva_isgal_etmez():
    def kotu_fabrika():
        raise RuntimeError("fabrika")

    async def uzun():
        await asyncio.sleep(0.1)
        return 1

    async def kisa():
        return 2

    t0 = time.monotonic()
    s = run(sinirli_calistir([uzun, kotu_fabrika, kisa], limit=2))
    assert [x.durum for x in s] == ["tamam", "hata", "tamam"]
    assert isinstance(s[1].hata, RuntimeError)
    assert time.monotonic() - t0 < 0.2


def test_is_zaman_asimi_ve_gercek_iptal():
    iptal_gordu = []

    async def yavas():
        try:
            await asyncio.sleep(1.0)
        except asyncio.CancelledError:
            iptal_gordu.append(True)
            raise
        return "bitti"

    async def hizli():
        return 5

    t0 = time.monotonic()
    s = run(sinirli_calistir([yavas, hizli], limit=2, is_zaman_asimi=0.05))
    assert [x.durum for x in s] == ["zaman_asimi", "tamam"]
    assert iptal_gordu == [True]
    assert time.monotonic() - t0 < 0.5


def test_is_zaman_asimi_kendi_baslangicindan():
    async def is_():
        await asyncio.sleep(0.05)
        return 1

    s = run(sinirli_calistir([is_ for _ in range(4)], limit=1, is_zaman_asimi=0.12))
    assert [x.durum for x in s] == ["tamam"] * 4


def test_isin_kendi_timeouterror_u_hatadir():
    async def is_():
        raise TimeoutError("benim")

    s = run(sinirli_calistir([is_], limit=1))
    assert s[0].durum == "hata"
    assert isinstance(s[0].hata, TimeoutError)


def test_toplam_zaman_asimi():
    cagrilan = []

    def fab(i):
        def f():
            cagrilan.append(i)

            async def is_():
                await asyncio.sleep(0.2)
                return i
            return is_()
        return f

    async def ana():
        t0 = time.monotonic()
        s = await sinirli_calistir([fab(i) for i in range(10)], limit=2, toplam_zaman_asimi=0.3)
        gecen = time.monotonic() - t0
        kalan = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
        return s, gecen, kalan

    s, gecen, kalan = run(ana())
    assert [x.durum for x in s] == ["tamam", "tamam"] + ["iptal"] * 8
    assert [x.deger for x in s[:2]] == [0, 1]
    assert sorted(cagrilan) == [0, 1, 2, 3]
    assert gecen < 0.5
    assert kalan == []


def test_toplam_zaman_asimi_erken_biterse_beklemez():
    async def is_():
        await asyncio.sleep(0.01)
        return 1

    t0 = time.monotonic()
    s = run(sinirli_calistir([is_] * 3, limit=3, toplam_zaman_asimi=2.0))
    assert [x.durum for x in s] == ["tamam"] * 3
    assert time.monotonic() - t0 < 0.5


def test_toplam_zaman_asimi_iptal_edilen_is_sonlanir():
    sonlandi = []

    async def is_():
        try:
            await asyncio.sleep(5)
        finally:
            sonlandi.append(True)

    s = run(sinirli_calistir([is_, is_], limit=2, toplam_zaman_asimi=0.05))
    assert [x.durum for x in s] == ["iptal", "iptal"]
    assert sonlandi == [True, True]


def test_dis_iptal_temiz_kapanis():
    iptal = []
    baslayan = []

    def fab(i):
        async def is_():
            baslayan.append(i)
            try:
                await asyncio.sleep(5)
            except asyncio.CancelledError:
                await asyncio.sleep(0.01)  # temizlik zaman alır
                iptal.append(i)
                raise
        return is_

    async def ana():
        dis = asyncio.create_task(sinirli_calistir([fab(i) for i in range(5)], limit=3))
        await asyncio.sleep(0.05)
        dis.cancel()
        with pytest.raises(asyncio.CancelledError):
            await dis
        kalan = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
        return kalan

    kalan = run(ana())
    assert sorted(baslayan) == [0, 1, 2]
    assert sorted(iptal) == [0, 1, 2]
    assert kalan == []


def test_cok_is():
    async def is_(i):
        await asyncio.sleep(0)
        return i

    s = run(sinirli_calistir([lambda i=i: is_(i) for i in range(3000)], limit=50))
    assert [x.deger for x in s] == list(range(3000))


def test_none_deger():
    async def is_():
        return None

    s = run(sinirli_calistir([is_], limit=1))
    assert s[0] == Sonuc("tamam", None, None)


@pytest.mark.parametrize("kw", [dict(limit=0), dict(limit=-2), dict(limit=1, is_zaman_asimi=0),
                                dict(limit=1, toplam_zaman_asimi=-1)])
def test_gecersiz_parametre(kw):
    async def is_():
        return 1

    with pytest.raises(ValueError):
        run(sinirli_calistir([is_], **kw))
