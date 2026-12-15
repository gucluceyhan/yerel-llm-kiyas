def tckn_gecerli(s):
    if len(s) != 11 or not s.isdigit():
        return False
    d = [int(c) for c in s]
    d10 = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    d11 = sum(d[:10]) % 10
    return d[9] == d10 and d[10] == d11


def tckn_tamamla(ilk9):
    d = [int(c) for c in ilk9]
    d10 = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    d11 = (sum(d) + d10) % 10
    return ilk9 + str(d10) + str(d11)


def _sayi(s):
    t = s[4:] + s[:4]
    out = ""
    for c in t:
        if c.isdigit():
            out += c
        else:
            out += str(ord(c) - 55)
    return int(out)


def iban_gecerli(s):
    s = s.replace(" ", "")
    if len(s) != 26 or not s.upper().startswith("TR"):
        return False
    return _sayi(s) % 97 == 1


def iban_bicimle(s):
    s = s.replace(" ", "").upper()
    return " ".join(s[i:i + 4] for i in range(0, len(s), 4))


def iban_olustur(banka_kodu, hesap_no):
    bban = banka_kodu + "0" + hesap_no.zfill(16)
    kk = 98 - _sayi("TR00" + bban) % 97
    return "TR" + str(kk) + bban
