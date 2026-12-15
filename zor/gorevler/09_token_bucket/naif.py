import time


class HizSinirlayici:
    def __init__(self, oran, kapasite, global_oran, global_kapasite, saat=time.monotonic):
        self.o, self.k, self.go, self.gk, self.saat = oran, kapasite, global_oran, global_kapasite, saat
        self.kovalar = {}
        self.g = [global_kapasite, saat()]

    def _doldur(self, kova, oran, kap):
        simdi = self.saat()
        kova[0] = min(kap, kova[0] + (simdi - kova[1]) * oran)
        kova[1] = simdi

    def _kova(self, a):
        if a not in self.kovalar:
            self.kovalar[a] = [self.k, self.saat()]
        return self.kovalar[a]

    def izin(self, anahtar, maliyet=1.0):
        k = self._kova(anahtar)
        self._doldur(k, self.o, self.k)
        self._doldur(self.g, self.go, self.gk)
        if k[0] < maliyet:
            return False
        k[0] -= maliyet
        if self.g[0] < maliyet:
            return False
        self.g[0] -= maliyet
        return True

    def bekleme(self, anahtar, maliyet=1.0):
        k = self._kova(anahtar)
        self._doldur(k, self.o, self.k)
        if k[0] >= maliyet:
            return 0.0
        return (maliyet - k[0]) / self.o

    def kalan(self, anahtar):
        k = self._kova(anahtar)
        self._doldur(k, self.o, self.k)
        return k[0]
