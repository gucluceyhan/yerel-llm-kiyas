import asyncio


class _Ucus:
    __slots__ = ("gorev", "bekleyen")

    def __init__(self, gorev):
        self.gorev = gorev
        self.bekleyen = 0


class TekUcus:
    def __init__(self):
        self._u = {}

    def _birak(self, anahtar, ucus):
        if self._u.get(anahtar) is ucus:
            del self._u[anahtar]

    async def yap(self, anahtar, fabrika):
        ucus = self._u.get(anahtar)
        if ucus is None:
            aw = fabrika()
            ucus = _Ucus(asyncio.ensure_future(aw))
            self._u[anahtar] = ucus
            ucus.gorev.add_done_callback(lambda _t, a=anahtar, u=ucus: self._birak(a, u))
        ucus.bekleyen += 1
        try:
            return await asyncio.shield(ucus.gorev)
        except asyncio.CancelledError:
            if not ucus.gorev.done():
                ucus.bekleyen -= 1
                if ucus.bekleyen == 0:
                    ucus.gorev.cancel()
                    self._birak(anahtar, ucus)
            raise

    def suruyor_mu(self, anahtar):
        u = self._u.get(anahtar)
        return u is not None and not u.gorev.done()
