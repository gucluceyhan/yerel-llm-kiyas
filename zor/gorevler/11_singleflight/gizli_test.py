import asyncio
import time

import pytest

from cozum import TekUcus


def run(c):
    return asyncio.run(c)


class Is:
    def __init__(self, sure=0.05, deger="veri", hata=None):
        self.sure, self.deger, self.hata = sure, deger, hata
        self.cagri = 0
        self.iptal = 0
        self.bitti = 0

    async def _calis(self):
        try:
            await asyncio.sleep(self.sure)
        except asyncio.CancelledError:
            self.iptal += 1
            raise
        self.bitti += 1
        if self.hata is not None:
            raise self.hata
        return self.deger

    def __call__(self):
        self.cagri += 1
        return self._calis()


def test_ornek_birlestirme():
    tu, is_ = TekUcus(), Is()

    async def ana():
        return await asyncio.gather(*[tu.yap("k", is_) for _ in range(10)])

    assert run(ana()) == ["veri"] * 10
    assert is_.cagri == 1


def test_ardisik_cagrilar_onbelleklenmez():
    tu, is_ = TekUcus(), Is(sure=0.01)

    async def ana():
        a = await tu.yap("k", is_)
        b = await tu.yap("k", is_)
        return a, b

    assert run(ana()) == ("veri", "veri")
    assert is_.cagri == 2


def test_suruyor_mu():
    tu, is_ = TekUcus(), Is(sure=0.05)

    async def ana():
        assert not tu.suruyor_mu("k")
        t = asyncio.create_task(tu.yap("k", is_))
        await asyncio.sleep(0.01)
        ortada = tu.suruyor_mu("k")
        await t
        return ortada, tu.suruyor_mu("k")

    assert run(ana()) == (True, False)


def test_hata_ayni_nesne_herkese():
    hata = ValueError("bozuk")
    tu, is_ = TekUcus(), Is(hata=hata)

    async def ana():
        return await asyncio.gather(*[tu.yap("k", is_) for _ in range(5)], return_exceptions=True)

    sonuc = run(ana())
    assert all(r is hata for r in sonuc)
    assert is_.cagri == 1


def test_hatadan_sonra_yeniden_calisir():
    tu = TekUcus()
    kotu, iyi = Is(sure=0.01, hata=RuntimeError("x")), Is(sure=0.01, deger=7)

    async def ana():
        with pytest.raises(RuntimeError):
            await tu.yap("k", kotu)
        assert not tu.suruyor_mu("k")
        return await tu.yap("k", iyi)

    assert run(ana()) == 7
    assert iyi.cagri == 1


def test_bir_bekleyen_iptal_digeri_devam():
    tu, is_ = TekUcus(), Is(sure=0.1)

    async def ana():
        a = asyncio.create_task(tu.yap("k", is_))
        b = asyncio.create_task(tu.yap("k", is_))
        await asyncio.sleep(0.02)
        b.cancel()
        with pytest.raises(asyncio.CancelledError):
            await b
        return await a

    assert run(ana()) == "veri"
    assert is_.iptal == 0
    assert is_.cagri == 1


def test_ilk_cagiran_iptal_digeri_devam():
    tu, is_ = TekUcus(), Is(sure=0.1)

    async def ana():
        a = asyncio.create_task(tu.yap("k", is_))
        await asyncio.sleep(0.01)
        b = asyncio.create_task(tu.yap("k", is_))
        await asyncio.sleep(0.01)
        a.cancel()
        with pytest.raises(asyncio.CancelledError):
            await a
        return await b

    assert run(ana()) == "veri"
    assert is_.iptal == 0
    assert is_.bitti == 1


def test_herkes_iptal_is_iptal():
    tu, is_ = TekUcus(), Is(sure=0.5)

    async def ana():
        ts = [asyncio.create_task(tu.yap("k", is_)) for _ in range(3)]
        await asyncio.sleep(0.02)
        for t in ts:
            t.cancel()
        await asyncio.gather(*ts, return_exceptions=True)
        hemen = tu.suruyor_mu("k")
        await asyncio.sleep(0.02)
        return hemen

    t0 = time.monotonic()
    assert run(ana()) is False
    assert is_.iptal == 1
    assert is_.bitti == 0
    assert time.monotonic() - t0 < 0.4


def test_herkes_iptal_sonra_yeni_is():
    tu = TekUcus()
    yavas_temizlik = {"bitti": False}

    async def eski():
        try:
            await asyncio.sleep(1)
        except asyncio.CancelledError:
            await asyncio.sleep(0.1)
            yavas_temizlik["bitti"] = True
            raise

    yeni = Is(sure=0.01, deger="yeni")

    async def ana():
        t = asyncio.create_task(tu.yap("k", eski))
        await asyncio.sleep(0.01)
        t.cancel()
        with pytest.raises(asyncio.CancelledError):
            await t
        sonuc = await tu.yap("k", yeni)
        return sonuc, yavas_temizlik["bitti"]

    assert run(ana()) == ("yeni", False)
    assert yeni.cagri == 1


def test_gec_katilan_ayni_sonucu_alir():
    tu, is_ = TekUcus(), Is(sure=0.06)

    async def ana():
        a = asyncio.create_task(tu.yap("k", is_))
        await asyncio.sleep(0.03)
        b = await tu.yap("k", is_)
        return await a, b

    assert run(ana()) == ("veri", "veri")
    assert is_.cagri == 1


def test_fabrika_senkron_hata():
    tu = TekUcus()

    def kotu():
        raise LookupError("fabrika")

    iyi = Is(sure=0.01, deger=3)

    async def ana():
        with pytest.raises(LookupError):
            await tu.yap("k", kotu)
        assert not tu.suruyor_mu("k")
        return await tu.yap("k", iyi)

    assert run(ana()) == 3


def test_farkli_anahtarlar_paralel():
    tu = TekUcus()
    a, b = Is(sure=0.2, deger="a"), Is(sure=0.2, deger="b")

    async def ana():
        return await asyncio.gather(tu.yap("a", a), tu.yap("b", b), tu.yap("a", a))

    t0 = time.monotonic()
    assert run(ana()) == ["a", "b", "a"]
    assert time.monotonic() - t0 < 0.3
    assert a.cagri == 1 and b.cagri == 1


def test_none_deger():
    tu, is_ = TekUcus(), Is(sure=0, deger=None)
    assert run(tu.yap(("bilesik", 1), is_)) is None


def test_bir_iptal_digerleri_hatayi_alir():
    hata = OSError("ag")
    tu, is_ = TekUcus(), Is(sure=0.05, hata=hata)

    async def ana():
        ts = [asyncio.create_task(tu.yap("k", is_)) for _ in range(3)]
        await asyncio.sleep(0.01)
        ts[0].cancel()
        return await asyncio.gather(*ts, return_exceptions=True)

    r = run(ana())
    assert isinstance(r[0], asyncio.CancelledError)
    assert r[1] is hata and r[2] is hata


def test_cok_anahtar():
    tu = TekUcus()
    sayac = {"n": 0}

    async def is_():
        sayac["n"] += 1
        await asyncio.sleep(0.001)
        return 1

    async def ana():
        return await asyncio.gather(*[tu.yap(i % 2000, is_) for i in range(6000)])

    assert sum(run(ana())) == 6000
    assert sayac["n"] == 2000
