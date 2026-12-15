def _rakam(s: str) -> bool:
    return all("0" <= c <= "9" for c in s)


def _tckn_son2(d: list[int]) -> tuple[int, int]:
    d10 = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    d11 = (sum(d[:9]) + d10) % 10
    return d10, d11


def tckn_gecerli(s) -> bool:
    if not isinstance(s, str) or len(s) != 11 or not _rakam(s) or s[0] == "0":
        return False
    d = [int(c) for c in s]
    return _tckn_son2(d) == (d[9], d[10])


def tckn_tamamla(ilk9: str) -> str:
    if not isinstance(ilk9, str) or len(ilk9) != 9 or not _rakam(ilk9) or ilk9[0] == "0":
        raise ValueError("geçersiz")
    a, b = _tckn_son2([int(c) for c in ilk9])
    return f"{ilk9}{a}{b}"


def _alnum(s: str) -> bool:
    return all("0" <= c <= "9" or "A" <= c <= "Z" for c in s)


def _mod97(s: str) -> int:
    t = s[4:] + s[:4]
    num = "".join(str(int(c, 36)) for c in t)
    return int(num) % 97


def _normal(s):
    if not isinstance(s, str):
        return None
    s = s.replace(" ", "").upper()
    if len(s) != 26 or not s.startswith("TR"):
        return None
    if not _rakam(s[2:9]) or s[9] != "0" or not _alnum(s[10:]):
        return None
    if _mod97(s) != 1:
        return None
    return s


def iban_gecerli(s) -> bool:
    return _normal(s) is not None


def iban_bicimle(s: str) -> str:
    n = _normal(s)
    if n is None:
        raise ValueError("geçersiz IBAN")
    return " ".join(n[i:i + 4] for i in range(0, 26, 4))


def iban_olustur(banka_kodu: str, hesap_no: str) -> str:
    if not isinstance(banka_kodu, str) or len(banka_kodu) != 5 or not _rakam(banka_kodu):
        raise ValueError("banka kodu")
    if not isinstance(hesap_no, str) or not 1 <= len(hesap_no) <= 16:
        raise ValueError("hesap no")
    h = hesap_no.upper()
    if not _alnum(h):
        raise ValueError("hesap no")
    bban = banka_kodu + "0" + h.rjust(16, "0")
    kk = 98 - _mod97("TR00" + bban)
    return f"TR{kk:02d}{bban}"
