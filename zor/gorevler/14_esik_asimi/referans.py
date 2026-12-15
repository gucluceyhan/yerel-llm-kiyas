import math


def _hazirla(ornekler):
    d = {}
    for t, v in ornekler:
        if isinstance(v, float) and math.isnan(v):
            continue
        d[t] = v
    return sorted(d.items())


def _kesisim(a, b, esik):
    (ta, va), (tb, vb) = a, b
    if vb == esik:
        return tb
    if va == esik:
        return ta
    return ta + (esik - va) * (tb - ta) / (vb - va)


def esik_asimlari(ornekler, esik, en_kisa=0.0, azami_bosluk=math.inf):
    if en_kisa < 0:
        raise ValueError("en_kisa negatif olamaz")
    if not azami_bosluk > 0:
        raise ValueError("azami_bosluk pozitif olmalı")
    p = _hazirla(ornekler)
    out = []
    bas = None
    for i, (t, v) in enumerate(p):
        bagli = i > 0 and t - p[i - 1][0] <= azami_bosluk
        if bas is not None and not bagli:
            out.append((bas, p[i - 1][0]))
            bas = None
        ust = v > esik
        if ust and bas is None:
            bas = _kesisim(p[i - 1], p[i], esik) if bagli else t
        elif not ust and bas is not None:
            out.append((bas, _kesisim(p[i - 1], p[i], esik)))
            bas = None
    if bas is not None:
        out.append((bas, p[-1][0]))
    return [(a, b) for a, b in out if b - a >= en_kisa]


def enerji(ornekler, azami_bosluk=math.inf):
    if not azami_bosluk > 0:
        raise ValueError("azami_bosluk pozitif olmalı")
    p = _hazirla(ornekler)
    s = 0.0
    for (t1, d1), (t2, d2) in zip(p, p[1:]):
        if t2 - t1 <= azami_bosluk:
            s += (t2 - t1) * (d1 + d2) / 2
    return s
