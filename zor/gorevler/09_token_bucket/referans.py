import time

_EPS = 1e-9


class _Kova:
    __slots__ = ("jeton", "son")

    def __init__(self, kapasite, simdi):
        self.jeton = float(kapasite)
        self.son = simdi

    def doldur(self, simdi, oran, kapasite):
        if simdi > self.son:
            self.jeton = min(kapasite, self.jeton + oran * (simdi - self.son))
            self.son = simdi


class HizSinirlayici:
    def __init__(self, oran, kapasite, global_oran, global_kapasite, saat=time.monotonic):
        if min(oran, kapasite, global_oran, global_kapasite) <= 0:
            raise ValueError("parametreler pozitif olmalı")
        self._o, self._k = oran, kapasite
        self._go, self._gk = global_oran, global_kapasite
        self._saat = saat
        self._g = None
        self._kovalar = {}

    def _hazirla(self, anahtar):
        simdi = self._saat()
        if self._g is None:
            self._g = _Kova(self._gk, simdi)
        self._g.doldur(simdi, self._go, self._gk)
        k = self._kovalar.get(anahtar)
        if k is None:
            k = self._kovalar[anahtar] = _Kova(self._k, simdi)
        k.doldur(simdi, self._o, self._k)
        return k

    def _dogrula(self, maliyet):
        if maliyet <= 0 or maliyet > self._k or maliyet > self._gk:
            raise ValueError("geçersiz maliyet")

    def izin(self, anahtar, maliyet=1.0):
        self._dogrula(maliyet)
        k = self._hazirla(anahtar)
        g = self._g
        if k.jeton >= maliyet - _EPS and g.jeton >= maliyet - _EPS:
            k.jeton = max(0.0, k.jeton - maliyet)
            g.jeton = max(0.0, g.jeton - maliyet)
            return True
        return False

    def bekleme(self, anahtar, maliyet=1.0):
        self._dogrula(maliyet)
        k = self._hazirla(anahtar)
        g = self._g

        def b(j, oran):
            return 0.0 if j >= maliyet - _EPS else (maliyet - j) / oran

        return max(b(k.jeton, self._o), b(g.jeton, self._go))

    def kalan(self, anahtar):
        if anahtar not in self._kovalar:
            return float(self._k)
        return self._hazirla(anahtar).jeton
