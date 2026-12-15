import asyncio


class TekUcus:
    def __init__(self):
        self.d = {}

    async def yap(self, anahtar, fabrika):
        if anahtar in self.d:
            return await self.d[anahtar]
        t = asyncio.ensure_future(fabrika())
        self.d[anahtar] = t
        r = await t
        del self.d[anahtar]
        return r

    def suruyor_mu(self, anahtar):
        return anahtar in self.d
