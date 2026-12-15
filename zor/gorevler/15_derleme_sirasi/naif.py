class DonguHatasi(Exception):
    def __init__(self, dongu):
        super().__init__(str(dongu))
        self.dongu = dongu


class EksikBagimlilik(Exception):
    pass


def derleme_asamalari(hedefler, bagimliliklar):
    seviye = {}
    yolda = set()

    def ziyaret(d, yol):
        if d in seviye:
            return seviye[d]
        if d in yolda:
            raise DonguHatasi(yol[yol.index(d):])
        yolda.add(d)
        s = 0
        for b in bagimliliklar[d]:
            s = max(s, ziyaret(b, yol + [b]) + 1)
        yolda.discard(d)
        seviye[d] = s
        return s

    for h in hedefler:
        ziyaret(h, [h])
    if not seviye:
        return []
    asamalar = [[] for _ in range(max(seviye.values()) + 1)]
    for d, s in seviye.items():
        asamalar[s].append(d)
    return [sorted(a) for a in asamalar]
