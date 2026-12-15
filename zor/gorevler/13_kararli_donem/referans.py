from collections import deque


def kararli_donemler(degerler, k, min_uzunluk=1):
    if k < 0:
        raise ValueError("k negatif olamaz")
    if min_uzunluk < 1:
        raise ValueError("min_uzunluk en az 1")
    n = len(degerler)
    if n == 0:
        return (0, 0, -1)
    mx, mn = deque(), deque()
    sol = 0
    sayi = 0
    en_uzun, bas = 0, -1
    for sag, v in enumerate(degerler):
        while mx and degerler[mx[-1]] < v:
            mx.pop()
        mx.append(sag)
        while mn and degerler[mn[-1]] > v:
            mn.pop()
        mn.append(sag)
        while degerler[mx[0]] - degerler[mn[0]] > k:
            sol += 1
            if mx[0] < sol:
                mx.popleft()
            if mn[0] < sol:
                mn.popleft()
        L = sag - sol + 1
        if L >= min_uzunluk:
            sayi += L - min_uzunluk + 1
        if L > en_uzun:
            en_uzun, bas = L, sol
    return (sayi, en_uzun, bas)
