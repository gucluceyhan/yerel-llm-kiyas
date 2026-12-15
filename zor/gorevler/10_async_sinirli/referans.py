import asyncio
from dataclasses import dataclass
from typing import Any


@dataclass
class Sonuc:
    durum: str
    deger: Any = None
    hata: BaseException | None = None


async def _tek(aw, zaman_asimi):
    if zaman_asimi is None:
        try:
            return Sonuc("tamam", deger=await aw)
        except Exception as e:  # noqa: BLE001
            return Sonuc("hata", hata=e)
    cm = asyncio.timeout(zaman_asimi)
    try:
        async with cm:
            deger = await aw
        return Sonuc("tamam", deger=deger)
    except TimeoutError as e:
        if cm.expired():
            return Sonuc("zaman_asimi")
        return Sonuc("hata", hata=e)
    except Exception as e:  # noqa: BLE001
        return Sonuc("hata", hata=e)


async def _iptal_et(gorevler):
    for t in gorevler:
        t.cancel()
    if gorevler:
        await asyncio.gather(*gorevler, return_exceptions=True)


async def sinirli_calistir(isler, limit, is_zaman_asimi=None, toplam_zaman_asimi=None):
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError("limit >= 1 olmalı")
    for z in (is_zaman_asimi, toplam_zaman_asimi):
        if z is not None and z <= 0:
            raise ValueError("zaman aşımı pozitif olmalı")
    n = len(isler)
    sonuclar = [None] * n
    loop = asyncio.get_running_loop()
    son_an = None if toplam_zaman_asimi is None else loop.time() + toplam_zaman_asimi
    calisan = {}  # task -> index
    sira = 0
    try:
        while sira < n or calisan:
            while sira < n and len(calisan) < limit:
                i = sira
                sira += 1
                try:
                    aw = isler[i]()
                except Exception as e:  # noqa: BLE001
                    sonuclar[i] = Sonuc("hata", hata=e)
                    continue
                calisan[asyncio.ensure_future(_tek(aw, is_zaman_asimi))] = i
            if not calisan:
                continue
            kalan = None if son_an is None else son_an - loop.time()
            if kalan is not None and kalan <= 0:
                break
            bitti, _ = await asyncio.wait(calisan, timeout=kalan, return_when=asyncio.FIRST_COMPLETED)
            for t in bitti:
                sonuclar[calisan.pop(t)] = t.result()
    except asyncio.CancelledError:
        await _iptal_et(list(calisan))
        raise
    if calisan:
        await _iptal_et(list(calisan))
        for i in calisan.values():
            sonuclar[i] = Sonuc("iptal")
    for i in range(n):
        if sonuclar[i] is None:
            sonuclar[i] = Sonuc("iptal")
    return sonuclar
