from collections import deque


class KayanPencere:
    def __init__(self, pencere):
        if not pencere > 0:
            raise ValueError("pencere pozitif olmalı")
        self.pencere = pencere
        self.ornekler = deque()   # (t, deger)
        self.maxq = deque()       # artmayan sırada değerler (eşitler korunur)
        self.minq = deque()       # azalmayan sırada değerler (eşitler korunur)
        self.toplam = 0.0
        self.simdi = None

    def _zaman(self, t):
        if self.simdi is not None and t < self.simdi:
            raise ValueError("zaman geri gidemez")
        self.simdi = t

    def _temizle(self):
        sinir = self.simdi - self.pencere
        while self.ornekler and self.ornekler[0][0] <= sinir:
            t, v = self.ornekler.popleft()
            self.toplam -= v
            if self.maxq and self.maxq[0] == v:
                self.maxq.popleft()
            if self.minq and self.minq[0] == v:
                self.minq.popleft()
        if not self.ornekler:
            self.toplam = 0.0

    def ekle(self, t, deger):
        self._zaman(t)
        self.ornekler.append((t, deger))
        self.toplam += deger
        while self.maxq and self.maxq[-1] < deger:
            self.maxq.pop()
        self.maxq.append(deger)
        while self.minq and self.minq[-1] > deger:
            self.minq.pop()
        self.minq.append(deger)
        self._temizle()

    def ilerlet(self, t):
        self._zaman(t)
        self._temizle()

    def adet(self):
        return len(self.ornekler)

    def ortalama(self):
        if not self.ornekler:
            return None
        return self.toplam / len(self.ornekler)

    def maksimum(self):
        return self.maxq[0] if self.ornekler else None

    def minimum(self):
        return self.minq[0] if self.ornekler else None
