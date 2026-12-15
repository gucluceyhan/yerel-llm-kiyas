import re


class SorguHatasi(Exception):
    pass


def _lex(s):
    toks = re.findall(r"'[^']*'|-?\d+\.\d+|-?\d+|[A-Za-z_]\w*|<>|!=|<=|>=|[=<>(),*]", s)
    return toks


def _lit(t):
    if t.startswith("'"):
        return t[1:-1]
    if t == "NULL":
        return None
    if t == "TRUE":
        return True
    if t == "FALSE":
        return False
    if re.fullmatch(r"-?\d+", t):
        return int(t)
    if re.fullmatch(r"-?\d+\.\d+", t):
        return float(t)
    return ("alan", t)


def sorgula(satirlar, sorgu):
    t = _lex(sorgu)
    i = 0
    if not t or t[0] != "SELECT":
        raise SorguHatasi("SELECT")
    i = 1
    secim = []
    while i < len(t) and t[i] not in ("WHERE", "ORDER", "LIMIT"):
        if t[i] != ",":
            secim.append(t[i])
        i += 1
    if not secim:
        raise SorguHatasi("secim")

    def deger(x, row):
        if isinstance(x, tuple):
            return row.get(x[1])
        return x

    def kosul():
        nonlocal i
        sol = ve()
        while i < len(t) and t[i] == "OR":
            i += 1
            sag = ve()
            sol = (lambda a, b: lambda r: a(r) or b(r))(sol, sag)
        return sol

    def ve():
        nonlocal i
        sol = degil()
        while i < len(t) and t[i] == "AND":
            i += 1
            sag = degil()
            sol = (lambda a, b: lambda r: a(r) and b(r))(sol, sag)
        return sol

    def degil():
        nonlocal i
        if t[i] == "NOT":
            i += 1
            f = degil()
            return lambda r: not f(r)
        return oge()

    def oge():
        nonlocal i
        if t[i] == "(":
            i += 1
            f = kosul()
            i += 1
            return f
        a = _lit(t[i])
        op = t[i + 1]
        if op == "IS":
            if t[i + 2] == "NOT":
                i += 4
                return lambda r: deger(a, r) is not None
            i += 3
            return lambda r: deger(a, r) is None
        if op == "IN" or (op == "NOT" and t[i + 2] == "IN"):
            neg = op == "NOT"
            i += 3 if neg else 2
            i += 1
            liste = []
            while t[i] != ")":
                if t[i] != ",":
                    liste.append(_lit(t[i]))
                i += 1
            i += 1
            return lambda r: (deger(a, r) in liste) != neg
        b = _lit(t[i + 2])
        i += 3

        def f(r):
            x, y = deger(a, r), deger(b, r)
            try:
                return {"=": x == y, "!=": x != y, "<>": x != y, "<": x < y, "<=": x <= y,
                        ">": x > y, ">=": x >= y}[op]
            except TypeError:
                return False
        return f

    rows = list(satirlar)
    if i < len(t) and t[i] == "WHERE":
        i += 1
        f = kosul()
        rows = [r for r in rows if f(r)]
    if i < len(t) and t[i] == "ORDER":
        i += 2
        anahtarlar = []
        while i < len(t) and t[i] != "LIMIT":
            if t[i] == ",":
                i += 1
                continue
            desc = i + 1 < len(t) and t[i + 1] == "DESC"
            anahtarlar.append(t[i])
            i += 2 if i + 1 < len(t) and t[i + 1] in ("ASC", "DESC") else 1
        rows.sort(key=lambda r: [(r.get(a) is None, str(r.get(a))) for a in anahtarlar], reverse=desc)
    if i < len(t) and t[i] == "LIMIT":
        n = int(t[i + 1])
        m = int(t[i + 3]) if i + 3 < len(t) else 0
        rows = rows[m:m + n]
    if secim == ["*"]:
        return rows
    return [{a: r.get(a) for a in secim} for r in rows]
