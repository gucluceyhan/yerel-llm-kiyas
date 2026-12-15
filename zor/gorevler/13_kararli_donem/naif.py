def kararli_donemler(degerler, k, min_uzunluk=1):
    n = len(degerler)
    sayi = 0
    en_uzun, bas = 0, -1
    for i in range(n):
        mx = mn = degerler[i]
        for j in range(i, n):
            mx = max(mx, degerler[j])
            mn = min(mn, degerler[j])
            if mx - mn > k:
                break
            L = j - i + 1
            if L >= min_uzunluk:
                sayi += 1
            if L > en_uzun:
                en_uzun, bas = L, i
    return (sayi, en_uzun, bas)
