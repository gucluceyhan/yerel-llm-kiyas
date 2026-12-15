import asyncio
from dataclasses import dataclass
from typing import Any


@dataclass
class Sonuc:
    durum: str
    deger: Any = None
    hata: BaseException | None = None


async def sinirli_calistir(isler, limit, is_zaman_asimi=None, toplam_zaman_asimi=None):
    sem = asyncio.Semaphore(limit)

    async def kos(coro):
        try:
            async with sem:
                return Sonuc("tamam", deger=await coro)
        except Exception as e:
            return Sonuc("hata", hata=e)

    async def tek(f):
        try:
            coro = f()
        except Exception as e:
            return Sonuc("hata", hata=e)
        if is_zaman_asimi:
            try:
                return await asyncio.wait_for(kos(coro), is_zaman_asimi)
            except asyncio.TimeoutError:
                return Sonuc("zaman_asimi")
        return await kos(coro)

    hepsi = asyncio.gather(*[tek(f) for f in isler])
    if toplam_zaman_asimi:
        return await asyncio.wait_for(hepsi, toplam_zaman_asimi)
    return await hepsi
