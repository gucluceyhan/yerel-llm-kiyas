import re


class EvalError(Exception):
    pass


class ParseError(EvalError):
    pass


class UnknownNameError(EvalError):
    pass


def _lex(s):
    toks = re.findall(r"\d+\.?\d*|\.\d+|[A-Za-z_]\w*|\|\||&&|==|!=|<=|>=|\S", s)
    return toks


def evaluate(src, env=None):
    env = env or {}
    toks = _lex(src)
    if not toks:
        raise ParseError("boş")
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        t = toks[pos[0]]
        pos[0] += 1
        return t

    def expr():
        c = orr()
        if peek() == "?":
            take()
            a = expr()
            take()
            b = expr()
            return a if c else b
        return c

    def orr():
        v = andd()
        while peek() == "||":
            take()
            r = andd()
            v = v or r
        return v

    def andd():
        v = cmp()
        while peek() == "&&":
            take()
            r = cmp()
            v = v and r
        return v

    def cmp():
        v = add()
        while peek() in ("==", "!=", "<", "<=", ">", ">="):
            op = take()
            r = add()
            v = {"==": v == r, "!=": v != r, "<": v < r, "<=": v <= r, ">": v > r, ">=": v >= r}[op]
        return v

    def add():
        v = mul()
        while peek() in ("+", "-"):
            op = take()
            r = mul()
            v = v + r if op == "+" else v - r
        return v

    def mul():
        v = power()
        while peek() in ("*", "/", "%"):
            op = take()
            r = power()
            v = v * r if op == "*" else v / r if op == "/" else v % r
        return v

    def power():
        v = unary()
        while peek() == "^":
            take()
            v = v ** unary()
        return v

    def unary():
        t = peek()
        if t == "-":
            take()
            return -unary()
        if t == "!":
            take()
            return not unary()
        return primary()

    def primary():
        t = take()
        if t == "(":
            v = expr()
            take()
            return v
        if t[0].isdigit() or t[0] == ".":
            return float(t) if "." in t else int(t)
        if t == "true":
            return True
        if t == "false":
            return False
        if peek() == "(":
            take()
            args = [expr()]
            while peek() == ",":
                take()
                args.append(expr())
            take()
            if t == "min":
                return min(args)
            if t == "max":
                return max(args)
            if t == "abs":
                return abs(args[0])
            raise UnknownNameError(t)
        if t in env:
            return env[t]
        raise UnknownNameError(t)

    v = expr()
    if pos[0] != len(toks):
        raise ParseError("fazla")
    return v
