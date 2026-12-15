BIR = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
ON = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
BUYUK = ["", "bin", "milyon", "milyar", "trilyon", "katrilyon"]


def uc(n):
    y, r = divmod(n, 100)
    o, b = divmod(r, 10)
    s = ""
    if y == 1:
        s += "yüz "
    elif y:
        s += BIR[y] + " yüz "
    if o:
        s += ON[o] + " "
    if b:
        s += BIR[b] + " "
    return s


def sayi_yaziya(n):
    if n == 0:
        return "sıfır"
    if n < 0:
        return "eksi " + sayi_yaziya(-n)
    s = ""
    i = 0
    while n:
        n, g = divmod(n, 1000)
        if g:
            if i == 1 and g == 1:
                s = "bin " + s
            else:
                s = uc(g) + (BUYUK[i] + " " if i else "") + s
        i += 1
    return s.strip()


def tutar_yaziya(tutar):
    x = float(tutar.replace(",", "."))
    lira = int(x)
    kurus = round((x - lira) * 100)
    if kurus == 0:
        return sayi_yaziya(lira) + " lira"
    if lira == 0:
        return sayi_yaziya(kurus) + " kuruş"
    return sayi_yaziya(lira) + " lira " + sayi_yaziya(kurus) + " kuruş"
