import re


class SorguHatasi(Exception):
    pass


_KW = {"SELECT", "WHERE", "ORDER", "BY", "ASC", "DESC", "LIMIT", "OFFSET", "AND", "OR", "NOT", "IS",
       "NULL", "IN", "TRUE", "FALSE"}
_TOK = re.compile(r"\s+|(?P<str>'(?:[^']|'')*')|(?P<num>-?[0-9]+(?:\.[0-9]+)?)(?![0-9A-Za-z_.])"
                  r"|(?P<id>[A-Za-z_][A-Za-z0-9_]*)|(?P<op><>|!=|<=|>=|[=<>(),*])")


def _lex(s):
    out, i = [], 0
    while i < len(s):
        m = _TOK.match(s, i)
        if not m or m.end() == i:
            raise SorguHatasi(f"beklenmeyen karakter: {s[i]!r}")
        i = m.end()
        k = m.lastgroup
        if k is None:
            continue
        v = m.group()
        if k == "str":
            out.append(("lit", v[1:-1].replace("''", "'")))
        elif k == "num":
            out.append(("lit", float(v) if "." in v else int(v)))
        elif k == "id":
            u = v.upper()
            if u in _KW:
                if u == "NULL":
                    out.append(("lit", None))
                elif u in ("TRUE", "FALSE"):
                    out.append(("lit", u == "TRUE"))
                else:
                    out.append(("kw", u))
            else:
                out.append(("id", v))
        else:
            out.append(("op", v))
    out.append(("end", None))
    return out


def _grup(v):
    if v is None:
        return 3
    if isinstance(v, bool):
        return 0
    if isinstance(v, (int, float)):
        return 1
    return 2


def _not(x):
    return None if x is None else not x


def _and(a, b):
    if a is False or b is False:
        return False
    if a is None or b is None:
        return None
    return True


def _or(a, b):
    if a is True or b is True:
        return True
    if a is None or b is None:
        return None
    return False


def _cmp(op, a, b):
    if a is None or b is None or _grup(a) != _grup(b):
        return None
    return {"=": a == b, "!=": a != b, "<>": a != b, "<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]


class _P:
    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self):
        return self.t[self.i]

    def take(self):
        x = self.t[self.i]
        self.i += 1
        return x

    def iskw(self, kw):
        return self.t[self.i] == ("kw", kw)

    def isop(self, op):
        return self.t[self.i] == ("op", op)

    def kw(self, kw):
        if not self.iskw(kw):
            raise SorguHatasi(f"{kw} bekleniyordu")
        self.i += 1

    def op(self, op):
        if not self.isop(op):
            raise SorguHatasi(f"'{op}' bekleniyordu")
        self.i += 1

    def alan(self):
        k, v = self.take()
        if k != "id":
            raise SorguHatasi("alan adı bekleniyordu")
        return v

    def sorgu(self):
        self.kw("SELECT")
        if self.isop("*"):
            self.take()
            secim = None
        else:
            secim = [self.alan()]
            while self.isop(","):
                self.take()
                secim.append(self.alan())
            if len(set(secim)) != len(secim):
                raise SorguHatasi("yinelenen alan")
        kosul = None
        if self.iskw("WHERE"):
            self.take()
            kosul = self.kosul()
        sira = []
        if self.iskw("ORDER"):
            self.take()
            self.kw("BY")
            while True:
                a = self.alan()
                desc = False
                if self.iskw("ASC"):
                    self.take()
                elif self.iskw("DESC"):
                    self.take()
                    desc = True
                sira.append((a, desc))
                if not self.isop(","):
                    break
                self.take()
        limit = offset = None
        if self.iskw("LIMIT"):
            self.take()
            limit = self.tamsayi()
            if self.iskw("OFFSET"):
                self.take()
                offset = self.tamsayi()
        if self.peek()[0] != "end":
            raise SorguHatasi("fazladan sözcük")
        return secim, kosul, sira, limit, offset

    def tamsayi(self):
        k, v = self.take()
        if k != "lit" or isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise SorguHatasi("negatif olmayan tam sayı bekleniyordu")
        return v

    def kosul(self):
        n = self.ve()
        while self.iskw("OR"):
            self.take()
            n = ("or", n, self.ve())
        return n

    def ve(self):
        n = self.degil()
        while self.iskw("AND"):
            self.take()
            n = ("and", n, self.degil())
        return n

    def degil(self):
        if self.iskw("NOT"):
            self.take()
            return ("not", self.degil())
        return self.oge()

    def islenen(self):
        k, v = self.take()
        if k == "id":
            return ("alan", v)
        if k == "lit":
            return ("lit", v)
        raise SorguHatasi("işlenen bekleniyordu")

    def sabit(self):
        k, v = self.take()
        if k != "lit":
            raise SorguHatasi("sabit bekleniyordu")
        return v

    def oge(self):
        if self.isop("("):
            self.take()
            n = self.kosul()
            self.op(")")
            return n
        sol = self.islenen()
        k, v = self.peek()
        if k == "op" and v in ("=", "!=", "<>", "<", "<=", ">", ">="):
            self.take()
            return ("cmp", v, sol, self.islenen())
        if self.iskw("IS"):
            self.take()
            neg = False
            if self.iskw("NOT"):
                self.take()
                neg = True
            k2, v2 = self.take()
            if (k2, v2) != ("lit", None):
                raise SorguHatasi("NULL bekleniyordu")
            return ("isnull", neg, sol)
        neg = False
        if self.iskw("NOT"):
            self.take()
            neg = True
        if self.iskw("IN"):
            self.take()
            self.op("(")
            liste = [self.sabit()]
            while self.isop(","):
                self.take()
                liste.append(self.sabit())
            self.op(")")
            n = ("in", sol, liste)
            return ("not", n) if neg else n
        raise SorguHatasi("karşılaştırma bekleniyordu")


def _deger(n, row):
    return row.get(n[1]) if n[0] == "alan" else n[1]


def _ev(n, row):
    k = n[0]
    if k == "or":
        return _or(_ev(n[1], row), _ev(n[2], row))
    if k == "and":
        return _and(_ev(n[1], row), _ev(n[2], row))
    if k == "not":
        return _not(_ev(n[1], row))
    if k == "cmp":
        return _cmp(n[1], _deger(n[2], row), _deger(n[3], row))
    if k == "isnull":
        r = _deger(n[2], row) is None
        return not r if n[1] else r
    if k == "in":
        x = _deger(n[1], row)
        if x is None:
            return None
        bilinmiyor = False
        for e in n[2]:
            if e is None:
                bilinmiyor = True
            elif _grup(e) == _grup(x) and e == x:
                return True
        return None if bilinmiyor else False
    raise SorguHatasi("iç hata")


def sorgula(satirlar, sorgu):
    if not isinstance(sorgu, str):
        raise SorguHatasi("metin bekleniyor")
    p = _P(_lex(sorgu))
    secim, kosul, sira, limit, offset = p.sorgu()
    rows = [r for r in satirlar if kosul is None or _ev(kosul, r) is True]
    for alan, desc in reversed(sira):
        def key(r, alan=alan):
            v = r.get(alan)
            g = _grup(v)
            return (g, v) if g != 3 else (g, 0)
        rows.sort(key=key, reverse=desc)
    if offset:
        rows = rows[offset:]
    if limit is not None:
        rows = rows[:limit]
    if secim is None:
        return [dict(r) for r in rows]
    return [{a: r.get(a) for a in secim} for r in rows]
