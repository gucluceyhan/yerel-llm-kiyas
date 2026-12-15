from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def _zone(tz: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError, TypeError) as e:
        raise ValueError(f"bilinmeyen saat dilimi: {tz!r}") from e


def _utc(s: str, z: ZoneInfo, fold: int) -> datetime:
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is not None:
        raise ValueError("saat dilimi bilgisi olmamalı")
    loc = dt.replace(tzinfo=z, fold=fold)
    u = loc.astimezone(timezone.utc)
    geri = u.astimezone(z).replace(tzinfo=None)
    if geri != dt:
        raise ValueError(f"olmayan yerel saat: {s}")
    return u


def _araliklar(araliklar, tz):
    z = _zone(tz)
    out = []
    for a, b in araliklar:
        ua = _utc(a, z, 0)
        ub = _utc(b, z, 1)
        if ub < ua:
            raise ValueError("bitiş başlangıçtan önce")
        if ub > ua:
            out.append((ua, ub))
    out.sort()
    merged = []
    for a, b in out:
        if merged and a <= merged[-1][1]:
            if b > merged[-1][1]:
                merged[-1][1] = b
        else:
            merged.append([a, b])
    return merged


def _fmt(d: datetime) -> str:
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def birlestir(araliklar, tz):
    return [(_fmt(a), _fmt(b)) for a, b in _araliklar(araliklar, tz)]


def toplam_sure(araliklar, tz):
    return int(sum((b - a).total_seconds() for a, b in _araliklar(araliklar, tz)))
