"""Gorsel kiyas ortak katmani: yollar, ayarlar, Chromium render, puanlama.
Tum esikler/agirliklar ortam degiskeniyle ezilebilir (varsayilanlar asagida, README'de tablo).
Render agi KAPALI calisir: data:/about: disindaki her istek engellenir ve sayilir.
"""
import json, os, re, threading
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

G = Path(os.environ.get("GORSEL_KOK", str(Path.home() / ".cache/qwen-kiyas/gorsel")))
GOREVLER = G / "gorevler"
SONUC = G / "sonuc"


def _f(ad: str, v: str) -> float:
    return float(os.environ.get(ad, v))


def _agirlik(ad: str, v: str) -> dict:
    d = {k.strip(): float(x) for k, x in (p.split("=") for p in os.environ.get(ad, v).split(","))}
    t = sum(d.values())
    return {k: x / t for k, x in d.items()}


SVG_GEN, SVG_YUK = int(_f("SVG_GENISLIK", "800")), int(_f("SVG_YUKSEKLIK", "600"))
HTML_GEN, HTML_YUK = int(_f("HTML_GENISLIK", "1280")), int(_f("HTML_YUKSEKLIK", "800"))
RENDER_ZAMAN_MS = _f("RENDER_ZAMAN_MS", "15000")       # set_content/screenshot zaman asimi
RENDER_BEKLE_MS = _f("RENDER_BEKLE_MS", "300")         # load sonrasi bekleme (animasyon/yerlesim)
SVG_VARYANS_ESIK = _f("SVG_VARYANS_ESIK", "8")         # gri ton std (0-255); alti = bos/tek renk
SVG_RENK_ESIK = _f("SVG_RENK_ESIK", "4")               # 4 bit/kanal nicemlemede, piksellerin >=%0.5'ini tutan renk sayisi
SVG_RENK_PAY = _f("SVG_RENK_PAY", "0.005")
SVG_AGIRLIK = _agirlik("SVG_AGIRLIK", "xml=0.15,viewbox=0.10,oge=0.45,render=0.30")
HTML_AGIRLIK = _agirlik("HTML_AGIRLIK", "ssim=0.4,kenar=0.4,renk=0.2")
HTML_KONSOL_CEZA = _f("HTML_KONSOL_CEZA", "0.05")      # konsol hatasi basina puan kesintisi
HTML_KONSOL_CEZA_AZAMI = _f("HTML_KONSOL_CEZA_AZAMI", "0.3")
HTML_SSIM_GEN = int(_f("HTML_SSIM_GENISLIK", "128"))   # SSIM oncesi gri kucultme genisligi
SSIM_PENCERE = int(_f("SSIM_PENCERE", "7"))
SSIM_DOKU_ESIK = _f("SSIM_DOKU_ESIK", "25")             # SSIM yalniz (var_a+var_b) bu esigi asan pencerelerde ortalanir

HTML_KENAR_IZGARA = int(_f("HTML_KENAR_IZGARA", "32"))  # kenar yogunlugu izgarasi genisligi (hucre)
HTML_RENK_GEN = int(_f("HTML_RENK_GENISLIK", "64"))
HTML_RENK_OLCEK = _f("HTML_RENK_OLCEK", "64")          # ortalama mutlak fark bu degerde renk puani 0 olur

_KILIT = threading.Lock()  # Playwright sync API thread-guvenli degil: render'lar sirali


def blok_cikar(metin: str, tur: str) -> str | None:
    """Son ```svg / ```html blogu; yoksa icinde <svg / <html gecen son blok."""
    dil = {"svg": "svg|xml", "html": "html"}[tur]
    b = re.findall(rf"```(?:{dil})[ \t]*\n(.*?)```", metin, re.S | re.I)
    if not b:
        isaret = "<svg" if tur == "svg" else "<html"
        b = [x for x in re.findall(r"```[\w-]*[ \t]*\n(.*?)```", metin, re.S) if isaret in x.lower()]
    return b[-1] if b else None


def render(html: str, gen: int, yuk: int, cikti: Path, js: str | None = None, js_arg=None) -> dict:
    from playwright.sync_api import sync_playwright
    hatalar, engellenen, olcum = [], [], None
    with _KILIT, sync_playwright() as p:
        b = p.chromium.launch()
        try:
            ctx = b.new_context(viewport={"width": gen, "height": yuk}, device_scale_factor=1)

            def yol(route):
                u = route.request.url
                if u.startswith(("data:", "about:", "blob:")):
                    route.continue_()
                else:
                    engellenen.append(u[:200])
                    route.abort()

            ctx.route("**/*", yol)
            pg = ctx.new_page()
            pg.set_default_timeout(RENDER_ZAMAN_MS)
            pg.on("console", lambda m: hatalar.append(m.text[:300]) if m.type == "error" else None)
            pg.on("pageerror", lambda e: hatalar.append(f"pageerror: {str(e)[:300]}"))
            pg.set_content(html, wait_until="load")
            pg.wait_for_timeout(RENDER_BEKLE_MS)
            if js:
                olcum = pg.evaluate(js, js_arg)
            pg.screenshot(path=str(cikti), clip={"x": 0, "y": 0, "width": gen, "height": yuk})
        finally:
            b.close()
    return {"konsol_hatalari": hatalar, "engellenen_istekler": engellenen, "olcum": olcum}


# ---------------- SVG ----------------
_SVG_JS = """(beklenen) => {
  const kok = document.querySelector('#kok > svg');
  if (!kok) return {kok: false, ogeler: []};
  const gorunur = el => { try { const b = el.getBBox(); return b.width * b.height > 0; } catch (e) { return false; } };
  return {kok: true, ogeler: beklenen.map(o => {
    if (o.id) { const el = kok.querySelector('[id="' + o.id + '"]'); return {var: !!el, gorunur: !!el && gorunur(el)}; }
    const els = [...kok.querySelectorAll('[class]')].filter(e => (e.getAttribute('class') || '').split(/\\s+/).includes(o.class));
    return {sayi: els.length, gorunur_sayi: els.filter(gorunur).length};
  })};
}"""


def _svg_sarmal(svg: str) -> str:
    svg = re.sub(r"<\?xml[^>]*\?>|<!DOCTYPE[^>]*>", "", svg, flags=re.I)
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>html,body{margin:0;background:#fff}"
            f"#kok{{width:{SVG_GEN}px;height:{SVG_YUK}px;overflow:hidden}}"
            f"#kok>svg{{width:{SVG_GEN}px;height:{SVG_YUK}px;display:block}}</style></head>"
            f"<body><div id='kok'>{svg}</div></body></html>")


def _goruntu_cesitliligi(png: Path) -> dict:
    a = np.asarray(Image.open(png).convert("RGB"), dtype=np.uint8)
    gri_std = float(np.asarray(Image.fromarray(a).convert("L"), dtype=np.float64).std())
    q = (a >> 4).reshape(-1, 3).astype(np.int32)
    kod = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]
    say = np.bincount(kod, minlength=4096)
    renk = int((say >= SVG_RENK_PAY * kod.size).sum())
    return {"gri_std": round(gri_std, 2), "baskin_renk_sayisi": renk}


def svg_puanla(meta: dict, svg: str, ornek: Path) -> dict:
    (ornek / "cevap.svg").write_text(svg, encoding="utf-8")
    r: dict = {"tur": "svg"}
    try:
        kok = ET.fromstring(svg.strip())
        r["xml_gecerli"] = kok.tag.split("}")[-1] == "svg"
        r["xml_hata"] = None if r["xml_gecerli"] else f"kok etiket: {kok.tag}"
        vb = kok.get("viewBox")
    except ET.ParseError as h:
        r["xml_gecerli"], r["xml_hata"] = False, str(h)[:200]
        m = re.search(r"<svg\b[^>]*\bviewBox\s*=\s*[\"']([^\"']*)", svg)
        vb = m.group(1) if m else None
    r["viewbox"] = vb
    r["viewbox_dogru"] = bool(vb) and [float(x) for x in re.split(r"[\s,]+", vb.strip()) if x] == [0, 0, SVG_GEN, SVG_YUK]
    beklenen = meta["beklenen_ogeler"]
    try:
        rd = render(_svg_sarmal(svg), SVG_GEN, SVG_YUK, ornek / "render.png", _SVG_JS,
                    [{"id": o.get("id"), "class": o.get("class")} for o in beklenen])
        r["render_hata"] = None
    except Exception as h:
        rd, r["render_hata"] = {"olcum": None, "konsol_hatalari": [], "engellenen_istekler": []}, f"{type(h).__name__}: {h}"[:300]
    ol = rd["olcum"] or {"kok": False, "ogeler": [{} for _ in beklenen]}
    ogeler, oge_puanlari = [], []
    for o, m in zip(beklenen, ol["ogeler"]):
        if o.get("id"):
            p = 1.0 if m.get("gorunur") else (0.5 if m.get("var") else 0.0)
            ogeler.append({"id": o["id"], "var": bool(m.get("var")), "gorunur": bool(m.get("gorunur")), "puan": p})
        else:
            p = min((m.get("gorunur_sayi") or 0) / o["en_az"], 1.0)
            ogeler.append({"class": o["class"], "en_az": o["en_az"], "sayi": m.get("sayi", 0),
                           "gorunur_sayi": m.get("gorunur_sayi", 0), "puan": round(p, 3)})
        oge_puanlari.append(p)
    r["ogeler"] = ogeler
    r["oge_orani"] = round(sum(oge_puanlari) / len(oge_puanlari), 4) if oge_puanlari else 0.0
    if (ornek / "render.png").exists() and ol.get("kok"):
        c = _goruntu_cesitliligi(ornek / "render.png")
        r.update(c)
        r["render_puani"] = (0.5 * (c["gri_std"] >= SVG_VARYANS_ESIK) + 0.5 * (c["baskin_renk_sayisi"] >= SVG_RENK_ESIK))
    else:
        r["render_puani"] = 0.0
    r["konsol_hatalari"], r["engellenen_istekler"] = rd["konsol_hatalari"], rd["engellenen_istekler"]
    bil = {"xml": float(r["xml_gecerli"]), "viewbox": float(r["viewbox_dogru"]), "oge": r["oge_orani"],
           "render": r["render_puani"]}
    r["bilesenler"] = bil
    r["puan"] = round(sum(SVG_AGIRLIK.get(k, 0) * v for k, v in bil.items()), 4)
    return r


# ---------------- HTML ----------------
def _gri(png: Path, gen: int) -> np.ndarray:
    im = Image.open(png).convert("L")
    return np.asarray(im.resize((gen, round(im.height * gen / im.width)), Image.LANCZOS), dtype=np.float64)


def _kutu(x: np.ndarray, k: int) -> np.ndarray:
    """k x k kutu ortalamasi (gecerli bolge), cumsum ile."""
    c = np.pad(x, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def ssim(a: np.ndarray, b: np.ndarray, k: int = SSIM_PENCERE) -> float:
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ma, mb = _kutu(a, k), _kutu(b, k)
    va, vb = _kutu(a * a, k) - ma ** 2, _kutu(b * b, k) - mb ** 2
    kv = _kutu(a * b, k) - ma * mb
    s = ((2 * ma * mb + c1) * (2 * kv + c2)) / ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2))
    # Duz (tek renk) bolgeler iki bos yuzeyde de SSIM=1 verir; bos sayfa odullendirilmesin diye
    # yalniz en az bir tarafta doku olan pencereler ortalanir.
    maske = (va + vb) > SSIM_DOKU_ESIK
    return float(s[maske].mean()) if maske.any() else float(s.mean())


def _kenar_izgara(g: np.ndarray, hucre_gen: int) -> np.ndarray:
    gx, gy = np.zeros_like(g), np.zeros_like(g)
    gx[:, 1:-1], gy[1:-1, :] = g[:, 2:] - g[:, :-2], g[2:, :] - g[:-2, :]
    mag = np.hypot(gx, gy)
    h = g.shape[1] // hucre_gen
    H, W = (g.shape[0] // h) * h, hucre_gen * h
    return mag[:H, :W].reshape(H // h, h, hucre_gen, h).mean(axis=(1, 3))


def kenar_benzerligi(a: np.ndarray, b: np.ndarray) -> float:
    """Kenar yogunlugu izgaralarinin kosinus benzerligi (bos sayfa -> 0)."""
    x, y = _kenar_izgara(a, HTML_KENAR_IZGARA).ravel(), _kenar_izgara(b, HTML_KENAR_IZGARA).ravel()
    n = np.linalg.norm(x) * np.linalg.norm(y)
    return float(x @ y / n) if n > 0 else 0.0


def renk_benzerligi(pa: Path, pb: Path) -> tuple[float, float]:
    def k(p):
        im = Image.open(p).convert("RGB")
        return np.asarray(im.resize((HTML_RENK_GEN, round(im.height * HTML_RENK_GEN / im.width)), Image.BOX), dtype=np.float64)
    mae = float(np.abs(k(pa) - k(pb)).mean())
    return max(0.0, 1 - mae / HTML_RENK_OLCEK), mae


def html_karsilastir(hedef: Path, aday: Path) -> dict:
    ga, gb = _gri(hedef, HTML_SSIM_GEN), _gri(aday, HTML_SSIM_GEN)
    rb, mae = renk_benzerligi(hedef, aday)
    ka, kb = _gri(hedef, HTML_GEN), _gri(aday, HTML_GEN)
    return {"ssim": round(ssim(ga, gb), 4), "kenar": round(kenar_benzerligi(ka, kb), 4),
            "renk": round(rb, 4), "renk_mae": round(mae, 2)}


def html_puanla(gdir: Path, html: str, ornek: Path) -> dict:
    (ornek / "cevap.html").write_text(html, encoding="utf-8")
    r: dict = {"tur": "html"}
    try:
        rd = render(html, HTML_GEN, HTML_YUK, ornek / "render.png")
        r["render_hata"] = None
    except Exception as h:
        rd, r["render_hata"] = {"konsol_hatalari": [], "engellenen_istekler": []}, f"{type(h).__name__}: {h}"[:300]
    r["konsol_hata_sayisi"] = len(rd["konsol_hatalari"])
    r["konsol_hatalari"] = rd["konsol_hatalari"][:20]
    r["engellenen_istekler"] = rd["engellenen_istekler"][:20]
    if r["render_hata"] or not (ornek / "render.png").exists():
        r.update(bilesenler={}, ceza=0.0, puan=0.0)
        return r
    bil = html_karsilastir(gdir / "hedef.png", ornek / "render.png")
    r["bilesenler"] = bil
    ham = sum(HTML_AGIRLIK.get(k, 0) * max(bil[k], 0.0) for k in HTML_AGIRLIK)
    r["ceza"] = round(min(HTML_KONSOL_CEZA * r["konsol_hata_sayisi"], HTML_KONSOL_CEZA_AZAMI), 4)
    r["puan"] = round(max(ham - r["ceza"], 0.0), 4)
    return r


def puanla(gdir: Path, metin: str, ornek: Path) -> dict:
    """Model yanit metninden blogu cikarir, dosyaya yazar, render eder, puanlar."""
    meta = json.loads((gdir / "meta.json").read_text(encoding="utf-8"))
    ornek.mkdir(parents=True, exist_ok=True)
    for eski in ("render.png", "cevap.svg", "cevap.html"):
        (ornek / eski).unlink(missing_ok=True)
    blok = blok_cikar(metin, meta["tur"])
    if blok is None:
        return {"tur": meta["tur"], "blok_yok": True, "puan": 0.0}
    r = svg_puanla(meta, blok, ornek) if meta["tur"] == "svg" else html_puanla(gdir, blok, ornek)
    r["blok_yok"] = False
    return r


def gorev_listesi() -> list[Path]:
    return sorted(p for p in GOREVLER.iterdir() if (p / "gorev.md").exists() and (p / "meta.json").exists())
