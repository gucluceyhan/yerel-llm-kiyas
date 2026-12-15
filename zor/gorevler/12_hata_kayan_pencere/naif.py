from collections import deque


class KayanPencere:
    def __init__(self, pencere):
        self.pencere = pencere
        self.ornekler = deque()
        self.maxq = deque()
        self.minq = deque()
        self.toplam = 0.0
        self.simdi = None

    def _temizle(self):
        sinir = self.simdi - self.pencere
        while self.ornekler and self.ornekler[0][0] <= sinir:
            t, v = self.ornekler.popleft()
            self.toplam -= v
            if self.maxq and self.maxq[0] == v:
                self.maxq.popleft()
            if self.minq and self.minq[0] == v:
                self.minq.popleft()

    def ekle(self, t, deger):
        if self.simdi is not None and t < self.simdi:
            raise ValueError("geri")
        self.simdi = t
        self.ornekler.append((t, deger))
        self.toplam += deger
        while self.maxq and self.maxq[-1] <= deger:
            self.maxq.pop()
        self.maxq.append(deger)
        while self.minq and self.minq[-1] > deger:
            self.minq.pop()
        self.minq.append(deger)
        self._temizle()

    def ilerlet(self, t):
        self.simdi = t
        while self.ornekler and self.ornekler[0][0] <= t - self.pencere:
            t0, v = self.ornekler.popleft()
            self.toplam -= v
        self.maxq = deque(sorted((v for _, v in self.ornekler), reverse=True))
        self.minq = deque(sorted(v for _, v in self.ornekler))

    def adet(self):
        return len(self.ornekler)

    def ortalama(self):
        if not self.ornekler:
            return None
        return self.toplam / len(self.ornekler)

    def maksimum(self):
        return self.maxq[0] if self.maxq else None

    def minimum(self):
        return self.minq[0] if self.minq else None
