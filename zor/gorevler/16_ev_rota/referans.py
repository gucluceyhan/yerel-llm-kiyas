import heapq


def en_kisa_sure(n, yollar, baslangic, hedef, kapasite, baslangic_sarj, sarj_istasyonlari):
    if n < 1:
        raise ValueError("n >= 1 olmalı")

    def dugum(x):
        if not (isinstance(x, int) and 0 <= x < n):
            raise ValueError(f"geçersiz düğüm: {x}")

    dugum(baslangic)
    dugum(hedef)
    if kapasite < 0 or not 0 <= baslangic_sarj <= kapasite:
        raise ValueError("geçersiz batarya")
    komsu = [[] for _ in range(n)]
    for u, v, s, e in yollar:
        dugum(u)
        dugum(v)
        if s < 0 or e < 0:
            raise ValueError("negatif süre/enerji")
        komsu[u].append((v, s, e))
    for d, r in sarj_istasyonlari.items():
        dugum(d)
        if r < 1:
            raise ValueError("geçersiz şarj süresi")
    if baslangic == hedef:
        return 0
    INF = float("inf")
    W = kapasite + 1
    dist = [INF] * (n * W)
    bas = baslangic * W + baslangic_sarj
    dist[bas] = 0
    pq = [(0, baslangic, baslangic_sarj)]
    while pq:
        t, u, c = heapq.heappop(pq)
        if t > dist[u * W + c]:
            continue
        if u == hedef:
            return t
        r = sarj_istasyonlari.get(u)
        if r is not None and c < kapasite:
            k = u * W + c + 1
            if t + r < dist[k]:
                dist[k] = t + r
                heapq.heappush(pq, (t + r, u, c + 1))
        for v, s, e in komsu[u]:
            if e <= c:
                k = v * W + c - e
                nt = t + s
                if nt < dist[k]:
                    dist[k] = nt
                    heapq.heappush(pq, (nt, v, c - e))
    return -1
