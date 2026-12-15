import re
import sys


class EvalError(Exception):
    pass


class ParseError(EvalError):
    pass


class UnknownNameError(EvalError):
    pass


_TOK = re.compile(r"""
    (?P<ws>\s+)
  | (?P<num>[0-9]+(?:\.[0-9]+)?(?![0-9.A-Za-z_]))
  | (?P<id>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>\|\||&&|==|!=|<=|>=|[?:<>+\-*/%^!(),])
""", re.VERBOSE)


def _lex(src):
    toks = []
    i = 0
    while i < len(src):
        m = _TOK.match(src, i)
        if not m:
            raise ParseError(f"beklenmeyen karakter: {src[i]!r}")
        i = m.end()
        k = m.lastgroup
        v = m.group()
        if k == "ws":
            continue
        if k == "num":
            toks.append(("num", float(v) if "." in v else int(v)))
        elif k == "id":
            if v in ("true", "false"):
                toks.append(("bool", v == "true"))
            else:
                toks.append(("id", v))
        else:
            toks.append(("op", v))
    toks.append(("end", None))
    return toks


class _P:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self):
        return self.t[self.i]

    def isop(self, *ops):
        k, v = self.t[self.i]
        return k == "op" and v in ops

    def take(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    def expect(self, op):
        if not self.isop(op):
            raise ParseError(f"'{op}' bekleniyordu")
        self.i += 1

    def expr(self):
        c = self.orr()
        if self.isop("?"):
            self.take()
            a = self.expr()
            self.expect(":")
            b = self.expr()
            return ("tern", c, a, b)
        return c

    def orr(self):
        n = self.andd()
        while self.isop("||"):
            self.take()
            n = ("or", n, self.andd())
        return n

    def andd(self):
        n = self.cmp()
        while self.isop("&&"):
            self.take()
            n = ("and", n, self.cmp())
        return n

    def cmp(self):
        first = self.add()
        ops, rest = [], []
        while self.isop("==", "!=", "<", "<=", ">", ">="):
            ops.append(self.take()[1])
            rest.append(self.add())
        if not ops:
            return first
        return ("chain", [first] + rest, ops)

    def add(self):
        n = self.mul()
        while self.isop("+", "-"):
            op = self.take()[1]
            n = ("bin", op, n, self.mul())
        return n

    def mul(self):
        n = self.unary()
        while self.isop("*", "/", "%"):
            op = self.take()[1]
            n = ("bin", op, n, self.unary())
        return n

    def unary(self):
        if self.isop("-", "+", "!"):
            op = self.take()[1]
            return ("un", op, self.unary())
        return self.power()

    def power(self):
        b = self.primary()
        if self.isop("^"):
            self.take()
            return ("bin", "^", b, self.unary())
        return b

    def primary(self):
        k, v = self.take()
        if k in ("num", "bool"):
            return ("lit", v)
        if k == "id":
            if self.isop("("):
                self.take()
                args = []
                if not self.isop(")"):
                    args.append(self.expr())
                    while self.isop(","):
                        self.take()
                        args.append(self.expr())
                self.expect(")")
                return ("call", v, args)
            return ("var", v)
        if k == "op" and v == "(":
            n = self.expr()
            self.expect(")")
            return n
        raise ParseError("beklenmeyen sözcük")


def _isnum(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _num(x):
    if not _isnum(x):
        raise EvalError("sayı bekleniyor")
    return x


def _truth(x):
    return x if isinstance(x, bool) else x != 0


def _eq(a, b):
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    return a == b


def _cmp(op, a, b):
    if op == "==":
        return _eq(a, b)
    if op == "!=":
        return not _eq(a, b)
    a, b = _num(a), _num(b)
    return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]


def _arith(op, a, b):
    a, b = _num(a), _num(b)
    try:
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "/":
            return a / b
        if op == "%":
            return a % b
        r = a ** b
        if isinstance(r, complex):
            raise EvalError("karmaşık sonuç")
        return r
    except (ZeroDivisionError, OverflowError) as e:
        raise EvalError(str(e)) from e


def _ev(n, env):
    k = n[0]
    if k == "lit":
        return n[1]
    if k == "var":
        if n[1] not in env:
            raise UnknownNameError(n[1])
        v = env[n[1]]
        if not isinstance(v, (int, float, bool)):
            raise EvalError("geçersiz değişken türü")
        return v
    if k == "tern":
        return _ev(n[2], env) if _truth(_ev(n[1], env)) else _ev(n[3], env)
    if k == "or":
        return _truth(_ev(n[1], env)) or _truth(_ev(n[2], env))
    if k == "and":
        return _truth(_ev(n[1], env)) and _truth(_ev(n[2], env))
    if k == "chain":
        vals, ops = n[1], n[2]
        left = _ev(vals[0], env)
        for op, rn in zip(ops, vals[1:]):
            right = _ev(rn, env)
            if not _cmp(op, left, right):
                return False
            left = right
        return True
    if k == "un":
        v = _ev(n[2], env)
        if n[1] == "!":
            return not _truth(v)
        v = _num(v)
        return -v if n[1] == "-" else +v
    if k == "bin":
        return _arith(n[1], _ev(n[2], env), _ev(n[3], env))
    if k == "call":
        name, args = n[1], n[2]
        if name not in ("min", "max", "abs"):
            raise UnknownNameError(name)
        vals = [_num(_ev(a, env)) for a in args]
        if name == "abs":
            if len(vals) != 1:
                raise EvalError("abs tek argüman alır")
            return abs(vals[0])
        if not vals:
            raise EvalError("en az bir argüman")
        return min(vals) if name == "min" else max(vals)
    raise EvalError("bilinmeyen düğüm")


def evaluate(src, env=None):
    if not isinstance(src, str):
        raise ParseError("metin bekleniyor")
    if sys.getrecursionlimit() < 50000:
        sys.setrecursionlimit(50000)
    p = _P(_lex(src))
    tree = p.expr()
    if p.peek()[0] != "end":
        raise ParseError("fazladan sözcük")
    return _ev(tree, env or {})
