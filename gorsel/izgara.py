"""Her gorev icin modellerin en yuksek puanli render.png'sini yan yana koyan koyu temali PNG izgara.
Kullanim: rapor-venv/bin/python izgara.py <etiket1> <etiket2> ... [--cikti DIZIN] [--efor none,high]
html gorevlerinde ilk hucre HEDEF ekran goruntusudur. Cikti: gorsel/izgara/<gorev>.png (IZGARA_GEN x IZGARA_YUK)
"""
import argparse, json, os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import ortak

GEN, YUK = int(os.environ.get("IZGARA_GEN", "1600")), int(os.environ.get("IZGARA_YUK", "900"))
ARKA, HUCRE, YAZI, IKINCIL, VURGU = (os.environ.get(k, v) for k, v in (
    ("IZGARA_ARKA", "#11161f"), ("IZGARA_HUCRE", "#1b2230"), ("IZGARA_YAZI", "#eef1f5"),
    ("IZGARA_IKINCIL", "#8a96a0"), ("IZGARA_VURGU", "#43c2d6")))
FONT = os.environ.get("IZGARA_FONT", "/System/Library/Fonts/Supplemental/Arial Unicode.ttf")
BOSLUK = int(os.environ.get("IZGARA_BOSLUK", "24"))

ap = argparse.ArgumentParser()
ap.add_argument("etiketler", nargs="+")
ap.add_argument("--cikti", default=str(ortak.G / "izgara"))
ap.add_argument("--efor", default="none,high", help="secime katilacak eforlar")
a = ap.parse_args()
cikti = Path(a.cikti); cikti.mkdir(parents=True, exist_ok=True)
eforlar = set(a.efor.split(","))


def font(boy: int):
    try:
        return ImageFont.truetype(FONT, boy)
    except OSError:
        return ImageFont.load_default(size=boy)


def en_iyi(etiket: str, gorev: str) -> dict | None:
    adaylar = []
    for f in (ortak.SONUC / etiket / gorev).glob("*/sonuc.json"):
        r = json.loads(f.read_text())
        if "hata" not in r and r.get("efor") in eforlar and (f.parent / "render.png").exists():
            adaylar.append((r.get("puan", 0), f.parent.name, r, f.parent / "render.png"))
    if not adaylar:
        return None
    p, ad, r, png = max(adaylar, key=lambda x: (x[0], x[1]))
    return {"puan": p, "ornek": ad, "png": png}


def model_adi(etiket: str) -> str:
    oz = ortak.SONUC / etiket / "ozet.json"
    return etiket if not oz.exists() else (json.loads(oz.read_text()).get("etiket") or etiket)


for g in ortak.gorev_listesi():
    meta = json.loads((g / "meta.json").read_text(encoding="utf-8"))
    hucreler = []
    if meta["tur"] == "html":
        hucreler.append(("HEDEF", "ekran görüntüsü", g / "hedef.png"))
    for e in a.etiketler:
        s = en_iyi(e, g.name)
        hucreler.append((model_adi(e), f"puan {s['puan']:.2f} · {s['ornek']}" if s else "sonuç yok", s["png"] if s else None))
    n = len(hucreler)
    sut = min(n, int(os.environ.get("IZGARA_AZAMI_SUTUN", "4")))
    sat = -(-n // sut)
    ust = 90
    hg = (GEN - BOSLUK * (sut + 1)) // sut
    hy = (YUK - ust - BOSLUK * (sat + 1)) // sat
    im = Image.new("RGB", (GEN, YUK), ARKA)
    dr = ImageDraw.Draw(im)
    dr.text((BOSLUK, 22), meta["baslik"], fill=YAZI, font=font(34))
    dr.text((BOSLUK, 64), "SVG çizim" if meta["tur"] == "svg" else "Ekran görüntüsünden HTML", fill=IKINCIL, font=font(18))
    for k, (ad, alt, png) in enumerate(hucreler):
        x = BOSLUK + (k % sut) * (hg + BOSLUK)
        y = ust + BOSLUK + (k // sut) * (hy + BOSLUK)
        dr.rounded_rectangle((x, y, x + hg, y + hy), 14, fill=HUCRE)
        alan_y = hy - 70
        if png and Path(png).exists():
            r = Image.open(png).convert("RGB")
            r.thumbnail((hg - 20, alan_y - 10), Image.LANCZOS)
            im.paste(r, (x + (hg - r.width) // 2, y + 10 + (alan_y - 10 - r.height) // 2))
        else:
            dr.text((x + 20, y + alan_y // 2), "render yok", fill=IKINCIL, font=font(20))
        dr.text((x + 16, y + hy - 60), ad, fill=VURGU if ad == "HEDEF" else YAZI, font=font(22))
        dr.text((x + 16, y + hy - 30), alt, fill=IKINCIL, font=font(17))
    yol = cikti / f"{g.name}.png"
    im.save(yol)
    print(yol)
