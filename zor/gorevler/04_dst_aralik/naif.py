from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def _conv(araliklar, tz):
    z = ZoneInfo(tz)
    out = []
    for a, b in araliklar:
        da = datetime.fromisoformat(a)
        db = datetime.fromisoformat(b)
        if db < da:
            raise ValueError("ters")
        if db == da:
            continue
        out.append((da.replace(tzinfo=z).astimezone(timezone.utc),
                    db.replace(tzinfo=z).astimezone(timezone.utc)))
    out.sort()
    res = []
    for a, b in out:
        if res and a < res[-1][1]:
            res[-1][1] = max(res[-1][1], b)
        else:
            res.append([a, b])
    return res


def birlestir(araliklar, tz):
    f = "%Y-%m-%dT%H:%M:%SZ"
    return [(a.strftime(f), b.strftime(f)) for a, b in _conv(araliklar, tz)]


def toplam_sure(araliklar, tz):
    return int(sum((b - a).total_seconds() for a, b in _conv(araliklar, tz)))
