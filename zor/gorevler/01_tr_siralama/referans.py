_ALPHA = "abcçdefgğhıijklmnoöpqrsştuüvwxyz"
_RANK = {c: i for i, c in enumerate(_ALPHA)}
_CIRC = {"â": "a", "î": "i", "û": "u"}


def _lower_ch(ch: str) -> str:
    if ch == "I":
        return "ı"
    if ch == "İ":
        return "i"
    return ch.lower()


def _upper_ch(ch: str) -> str:
    if ch == "i":
        return "İ"
    if ch == "ı":
        return "I"
    return ch.upper()


def tr_lower(s: str) -> str:
    return "".join(_lower_ch(c) for c in s)


def tr_upper(s: str) -> str:
    return "".join(_upper_ch(c) for c in s)


def tr_title(s: str) -> str:
    out = []
    start = True
    for c in s:
        if c.isspace() or c == "-":
            out.append(c)
            start = True
        elif start:
            out.append(_upper_ch(c))
            start = False
        else:
            out.append(_lower_ch(c))
    return "".join(out)


def _key(w: str):
    prim, case, circ = [], [], []
    for ch in w:
        low = _lower_ch(ch)
        base = _CIRC.get(low, low)
        if base in _RANK:
            prim.append((2, _RANK[base]))
        elif len(base) == 1 and "0" <= base <= "9":
            prim.append((1, ord(base)))
        else:
            prim.append((0, ord(ch)))
        case.append(1 if ch != low else 0)
        circ.append(1 if low in _CIRC else 0)
    return (prim, case, circ)


def tr_sort(words: list[str], reverse: bool = False) -> list[str]:
    return sorted(words, key=_key, reverse=reverse)
