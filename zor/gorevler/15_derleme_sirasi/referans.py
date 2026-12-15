class DonguHatasi(Exception):
    def __init__(self, dongu):
        super().__init__(" -> ".join(dongu))
        self.dongu = dongu


class EksikBagimlilik(Exception):
    pass


def derleme_asamalari(hedefler, bagimliliklar):
    seviye = {}
    renk = {}  # 1: yolda (gri), 2: bitti
    for h in hedefler:
        if h in renk:
            continue
        if h not in bagimliliklar:
            raise EksikBagimlilik(h)
        yol = [h]
        renk[h] = 1
        yigin = [(h, iter(bagimliliklar[h]))]
        while yigin:
            dugum, it = yigin[-1]
            ilerledi = False
            for b in it:
                if b not in bagimliliklar:
                    raise EksikBagimlilik(b)
                r = renk.get(b)
                if r == 1:
                    dongu = yol[yol.index(b):]
                    k = dongu.index(min(dongu))
                    raise DonguHatasi(dongu[k:] + dongu[:k])
                if r is None:
                    renk[b] = 1
                    yol.append(b)
                    yigin.append((b, iter(bagimliliklar[b])))
                    ilerledi = True
                    break
            if not ilerledi:
                yigin.pop()
                yol.pop()
                renk[dugum] = 2
                deps = bagimliliklar[dugum]
                seviye[dugum] = 1 + max((seviye[d] for d in deps), default=-1)
    if not seviye:
        return []
    asamalar = [[] for _ in range(max(seviye.values()) + 1)]
    for d, s in seviye.items():
        asamalar[s].append(d)
    return [sorted(a) for a in asamalar]
