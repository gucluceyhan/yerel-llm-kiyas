_BIR = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
_ON = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
_BUYUK = ["", "bin", "milyon", "milyar", "trilyon", "katrilyon", "kentilyon"]
_SINIR = 10 ** 21


def _uc(n: int) -> list[str]:
    y, r = divmod(n, 100)
    o, b = divmod(r, 10)
    w = []
    if y:
        if y > 1:
            w.append(_BIR[y])
        w.append("yüz")
    if o:
        w.append(_ON[o])
    if b:
        w.append(_BIR[b])
    return w


def sayi_yaziya(n: int) -> str:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("int bekleniyor")
    if not -_SINIR < n < _SINIR:
        raise ValueError("aralık dışı")
    if n == 0:
        return "sıfır"
    neg = n < 0
    n = abs(n)
    gruplar = []
    while n:
        n, g = divmod(n, 1000)
        gruplar.append(g)
    w = []
    for i in range(len(gruplar) - 1, -1, -1):
        g = gruplar[i]
        if not g:
            continue
        if i == 1 and g == 1:
            w.append("bin")
            continue
        w.extend(_uc(g))
        if i:
            w.append(_BUYUK[i])
    s = " ".join(w)
    return "eksi " + s if neg else s


def tutar_yaziya(tutar: str) -> str:
    if not isinstance(tutar, str):
        raise TypeError("str bekleniyor")
    tam, sep, ond = tutar, "", ""
    for ayr in ".,":
        if ayr in tutar:
            tam, sep, ond = tutar.partition(ayr)
            break
    ascii_rakam = lambda s: s != "" and all("0" <= c <= "9" for c in s)
    if not ascii_rakam(tam):
        raise ValueError("geçersiz tutar")
    if sep and (not ascii_rakam(ond) or len(ond) > 2):
        raise ValueError("geçersiz tutar")
    lira = int(tam)
    kurus = int(ond.ljust(2, "0")) if sep else 0
    if lira >= _SINIR:
        raise ValueError("aralık dışı")
    if kurus == 0:
        return f"{sayi_yaziya(lira)} lira"
    if lira == 0:
        return f"{sayi_yaziya(kurus)} kuruş"
    return f"{sayi_yaziya(lira)} lira {sayi_yaziya(kurus)} kuruş"
