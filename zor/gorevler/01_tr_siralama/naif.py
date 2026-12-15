ALFABE = "abcçdefgğhıijklmnoöprsştuüvyz"


def tr_lower(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def tr_upper(s):
    return s.replace("i", "İ").upper()


def tr_title(s):
    return " ".join(w.capitalize() for w in s.split(" "))


def tr_sort(words, reverse=False):
    def key(w):
        out = []
        for c in tr_lower(w):
            if c in ALFABE:
                out.append(ALFABE.index(c))
            else:
                out.append(1000 + ord(c))
        return out
    return sorted(words, key=key, reverse=reverse)
