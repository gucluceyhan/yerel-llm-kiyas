import heapq


def en_kisa_sure(n, yollar, baslangic, hedef, kapasite, baslangic_sarj, sarj_istasyonlari):
    komsu = [[] for _ in range(n)]
    for u, v, s, e in yollar:
        komsu[u].append((v, s, e))
    en_iyi = {}
    pq = [(0, baslangic, baslangic_sarj)]
    while pq:
        t, u, c = heapq.heappop(pq)
        if u == hedef:
            return t
        if (u, c) in en_iyi:
            continue
        en_iyi[(u, c)] = t
        if u in sarj_istasyonlari and c < kapasite:
            heapq.heappush(pq, (t + (kapasite - c) * sarj_istasyonlari[u], u, kapasite))
        for v, s, e in komsu[u]:
            if c >= e:
                heapq.heappush(pq, (t + s, v, c - e))
    return -1
