import math


def _kes(a, b, esik):
    (ta, va), (tb, vb) = a, b
    return ta + (esik - va) * (tb - ta) / (vb - va)


def esik_asimlari(ornekler, esik, en_kisa=0.0, azami_bosluk=math.inf):
    p = sorted(ornekler)
    out = []
    bas = None
    for i, (t, v) in enumerate(p):
        if bas is not None and t - p[i - 1][0] > azami_bosluk:
            out.append((bas, p[i - 1][0]))
            bas = None
        if v > esik and bas is None:
            bas = _kes(p[i - 1], p[i], esik) if i > 0 else t
        elif v <= esik and bas is not None:
            out.append((bas, _kes(p[i - 1], p[i], esik)))
            bas = None
    if bas is not None:
        out.append((bas, p[-1][0]))
    return [(a, b) for a, b in out if b - a >= en_kisa]


def enerji(ornekler, azami_bosluk=math.inf):
    p = sorted(ornekler)
    s = 0.0
    for (t1, d1), (t2, d2) in zip(p, p[1:]):
        if t2 - t1 <= azami_bosluk:
            s += (t2 - t1) * (d1 + d2) / 2
    return s
