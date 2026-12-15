from datetime import date, datetime, timedelta

_AY = {n: i + 1 for i, n in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
_GUN = {n: i for i, n in enumerate("SUN MON TUE WED THU FRI SAT".split())}


def _deger(tok: str, lo: int, hi: int, adlar) -> int:
    if tok.isascii() and tok.isdigit():
        v = int(tok)
    elif adlar and tok.upper() in adlar:
        v = adlar[tok.upper()]
    else:
        raise ValueError(f"geçersiz değer: {tok!r}")
    if not lo <= v <= hi:
        raise ValueError(f"aralık dışı: {tok!r}")
    return v


def _alan(s: str, lo: int, hi: int, adlar=None) -> set[int]:
    out = set()
    for oge in s.split(","):
        if not oge:
            raise ValueError("boş öğe")
        govde, sep, adim = oge.partition("/")
        if sep:
            if not (adim.isascii() and adim.isdigit()) or int(adim) == 0:
                raise ValueError("geçersiz adım")
            s_ = int(adim)
        else:
            s_ = 1
        if govde == "*":
            a, b = lo, hi
        elif "-" in govde:
            x, _, y = govde.partition("-")
            a, b = _deger(x, lo, hi, adlar), _deger(y, lo, hi, adlar)
            if a > b:
                raise ValueError("a > b")
        else:
            a = _deger(govde, lo, hi, adlar)
            b = hi if sep else a
        out.update(range(a, b + 1, s_))
    return out


def _ayristir(ifade: str):
    alanlar = ifade.split()
    if len(alanlar) != 5:
        raise ValueError("5 alan gerekli")
    dk = _alan(alanlar[0], 0, 59)
    sa = _alan(alanlar[1], 0, 23)
    gun = _alan(alanlar[2], 1, 31)
    ay = _alan(alanlar[3], 1, 12, _AY)
    hg = {v % 7 for v in _alan(alanlar[4], 0, 7, _GUN)}
    ve = alanlar[2].startswith("*") or alanlar[4].startswith("*")
    return sorted(dk), sorted(sa), gun, ay, hg, ve


def _gun_uyar(d: date, gun, ay, hg, ve) -> bool:
    if d.month not in ay:
        return False
    a = d.day in gun
    b = (d.weekday() + 1) % 7 in hg
    return (a and b) if ve else (a or b)


def _sonraki(t: datetime, p) -> datetime:
    dk, sa, gun, ay, hg, ve = p
    d = t.date()
    sinir = d + timedelta(days=3000)
    ilk = True
    while d <= sinir:
        if _gun_uyar(d, gun, ay, hg, ve):
            for h in sa:
                if ilk and h < t.hour:
                    continue
                for m in dk:
                    if ilk and h == t.hour and m < t.minute:
                        continue
                    return datetime(d.year, d.month, d.day, h, m)
        ilk = False
        d += timedelta(days=1)
    raise ValueError("3000 gün içinde eşleşme yok")


def sonraki_calismalar(ifade: str, baslangic: datetime, adet: int) -> list[datetime]:
    p = _ayristir(ifade)
    if adet < 0:
        raise ValueError("adet negatif")
    if baslangic.tzinfo is not None:
        raise ValueError("naive datetime bekleniyor")
    t = baslangic.replace(second=0, microsecond=0) + timedelta(minutes=1)
    out = []
    for _ in range(adet):
        r = _sonraki(t, p)
        out.append(r)
        t = r + timedelta(minutes=1)
    return out
