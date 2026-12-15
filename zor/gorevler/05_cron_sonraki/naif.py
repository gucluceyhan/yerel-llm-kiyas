from datetime import datetime, timedelta


def _alan(s, lo, hi):
    out = set()
    for oge in s.split(","):
        adim = 1
        if "/" in oge:
            oge, a = oge.split("/")
            adim = int(a)
        if oge == "*":
            a, b = lo, hi
        elif "-" in oge:
            a, b = map(int, oge.split("-"))
        else:
            a = b = int(oge)
        if a < lo or b > hi:
            raise ValueError("aralık")
        out.update(range(a, b + 1, adim))
    return out


def sonraki_calismalar(ifade, baslangic, adet):
    f = ifade.split()
    if len(f) != 5:
        raise ValueError("alan")
    dk = _alan(f[0], 0, 59)
    sa = _alan(f[1], 0, 23)
    gun = _alan(f[2], 1, 31)
    ay = _alan(f[3], 1, 12)
    hg = _alan(f[4], 0, 6)
    t = baslangic.replace(second=0, microsecond=0) + timedelta(minutes=1)
    out = []
    while len(out) < adet:
        if (t.minute in dk and t.hour in sa and t.day in gun and t.month in ay
                and (t.weekday() + 1) % 7 in hg):
            out.append(t)
        t += timedelta(minutes=1)
    return out
