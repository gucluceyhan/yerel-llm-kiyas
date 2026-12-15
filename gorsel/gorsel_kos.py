"""Gorsel test: her gorev x efor x ornek -> modelden SVG/HTML -> Chromium render -> puan.
Kullanim: rapor-venv/bin/python gorsel_kos.py <port> <etiket> [--n 3] [--efor none,high] [--paralel 2] [--puanla]
Sonuc: gorsel/sonuc/<etiket>/<gorev>/<efor>_<i>/{yanit.md,dusunce.md,cevap.svg|cevap.html,render.png,sonuc.json} + ozet.json
Yarida kalirsa yeniden calistir: sonuc.json olan ornekler atlanir. --puanla: model cagirmadan yanit.md'lerden yeniden puanla.
Istek ayarlari zor_kos.py ile ayni; degerler env ile ezilebilir (README).
"""
import argparse, base64, json, os, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ortak

AZAMI = {"none": int(os.environ.get("GORSEL_AZAMI_NONE", "8192")), "high": int(os.environ.get("GORSEL_AZAMI_HIGH", "32768"))}
DUSUNCE_BUTCESI = int(os.environ.get("GORSEL_DUSUNCE_BUTCESI", "20480"))
ORNEKLEME = {"temperature": float(os.environ.get("GORSEL_TEMPERATURE", "0.6")),
             "top_p": float(os.environ.get("GORSEL_TOP_P", "0.95")), "top_k": int(os.environ.get("GORSEL_TOP_K", "20"))}
ISTEK_ZAMAN_SN = float(os.environ.get("GORSEL_ISTEK_ZAMAN_SN", "7200"))
SISTEM = {
    "svg": ("Sen deneyimli bir SVG illüstratörüsün. Görevi oku ve istenen sahneyi çiz. "
            "Yanıtının sonunda SVG dosyasının TAM içeriğini tek bir ```svg kod bloğu içinde ver. Dış kaynak kullanma."),
    "html": ("Sen deneyimli bir ön yüz geliştiricisisin. Ekteki ekran görüntüsünü incele ve görevi yap. "
             "Yanıtının sonunda dosyanın TAM içeriğini tek bir ```html kod bloğu içinde ver. Dış kaynak kullanma."),
}

ap = argparse.ArgumentParser()
ap.add_argument("port"); ap.add_argument("etiket")
ap.add_argument("--n", type=int, default=3)
ap.add_argument("--efor", default="none,high")
ap.add_argument("--paralel", type=int, default=2)
ap.add_argument("--puanla", action="store_true", help="model cagirmadan kayitli yanitlari yeniden puanla")
a = ap.parse_args()
URL = f"http://127.0.0.1:{a.port}/v1"
OUT = ortak.SONUC / a.etiket


def model_adi() -> str:
    with urllib.request.urlopen(f"{URL}/models", timeout=30) as y:
        return json.loads(y.read())["data"][0]["id"]


def mesajlar(gdir: Path, meta: dict) -> list:
    metin = (gdir / "gorev.md").read_text(encoding="utf-8")
    if meta["tur"] == "html":
        b64 = base64.b64encode((gdir / meta.get("hedef_png", "hedef.png")).read_bytes()).decode()
        icerik = [{"type": "text", "text": metin},
                  {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}]
    else:
        icerik = metin
    return [{"role": "system", "content": SISTEM[meta["tur"]]}, {"role": "user", "content": icerik}]


def sor(gdir: Path, meta: dict, efor: str) -> tuple[str, str, dict, float]:
    govde = {"model": MODEL, "messages": mesajlar(gdir, meta), "max_tokens": AZAMI[efor], **ORNEKLEME,
             "reasoning_effort": efor}
    if efor != "none":
        govde["thinking_token_budget"] = DUSUNCE_BUTCESI
    istek = urllib.request.Request(f"{URL}/chat/completions", json.dumps(govde).encode(),
                                   {"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(istek, timeout=ISTEK_ZAMAN_SN) as y:
        d = json.loads(y.read())
    m = d["choices"][0]["message"]
    u = d.get("usage", {})
    u["_bitis"] = d["choices"][0].get("finish_reason")
    return (m.get("content") or ""), (m.get("reasoning_content") or m.get("reasoning") or ""), u, time.time() - t


def is_(gdir: Path, efor: str, i: int) -> dict:
    d = OUT / gdir.name / f"{efor}_{i}"
    if (d / "sonuc.json").exists():
        return json.loads((d / "sonuc.json").read_text())
    d.mkdir(parents=True, exist_ok=True)
    meta = json.loads((gdir / "meta.json").read_text(encoding="utf-8"))
    try:
        icerik, dusunce, u, sure = sor(gdir, meta, efor)
    except Exception as h:
        r = {"gorev": gdir.name, "efor": efor, "i": i, "hata": f"{type(h).__name__}: {h}"[:300]}
        (d / "sonuc.json").write_text(json.dumps(r, ensure_ascii=False))
        return r
    (d / "yanit.md").write_text(icerik, encoding="utf-8")
    if dusunce:
        (d / "dusunce.md").write_text(dusunce, encoding="utf-8")
    p = ortak.puanla(gdir, icerik, d)
    r = {"gorev": gdir.name, "efor": efor, "i": i, "sure_sn": round(sure, 1),
         "tamamlama_token": u.get("completion_tokens"), "istem_token": u.get("prompt_tokens"),
         "dusunce_token": (u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
         "bitis": u.get("_bitis"), **p}
    (d / "sonuc.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print(f"{time.strftime('%H:%M:%S')} {gdir.name} {efor}#{i} puan={r['puan']} {r['sure_sn']}sn "
          f"{r['tamamlama_token']}tok", flush=True)
    return r


def ozet_yaz(model: str | None, sure: float | None) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    sonuclar = [json.loads(f.read_text()) for f in sorted(OUT.glob("*/*/sonuc.json"))]
    ort: dict = {}
    for r in sonuclar:
        if "hata" not in r:
            ort.setdefault(f"{r['gorev']}|{r['efor']}", []).append(r["puan"])
    onceki = json.loads((OUT / "ozet.json").read_text()) if (OUT / "ozet.json").exists() else {}
    (OUT / "ozet.json").write_text(json.dumps({
        "model": model or onceki.get("model"), "etiket": a.etiket, "sure_sn": sure if sure is not None else onceki.get("sure_sn"),
        "ortalama_puan": {k: round(sum(v) / len(v), 4) for k, v in sorted(ort.items())},
        "sonuclar": sonuclar}, ensure_ascii=False, indent=1))


gorevler = ortak.gorev_listesi()
if a.puanla:
    for f in sorted(OUT.glob("*/*/sonuc.json")):
        r = json.loads(f.read_text())
        if "hata" in r or not (f.parent / "yanit.md").exists():
            continue
        p = ortak.puanla(ortak.GOREVLER / r["gorev"], (f.parent / "yanit.md").read_text(encoding="utf-8"), f.parent)
        sakla = {k: r[k] for k in ("gorev", "efor", "i", "sure_sn", "tamamlama_token", "istem_token", "dusunce_token", "bitis") if k in r}
        f.write_text(json.dumps({**sakla, **p, "yeniden_puanlandi": True}, ensure_ascii=False, indent=1))
        print(r["gorev"], r["efor"], r["i"], "puan=", p["puan"], flush=True)
    ozet_yaz(None, None)
    print("YENIDEN PUANLANDI", a.etiket, flush=True)
    raise SystemExit(0)

MODEL = model_adi()
isler = [(g, e, i) for e in a.efor.split(",") for g in gorevler for i in range(1, a.n + 1)]
print(f"{MODEL}: {len(gorevler)} gorev, {len(isler)} istek, paralel {a.paralel}", flush=True)
t0 = time.time()
with ThreadPoolExecutor(a.paralel) as h:
    list(h.map(lambda x: is_(*x), isler))
OUT.mkdir(parents=True, exist_ok=True)
ozet_yaz(MODEL, round(time.time() - t0))
print("BITTI", round(time.time() - t0), "sn", flush=True)
