"""Zor kod yazma testi: her gorev x efor x ornek -> modelden cozum.py -> gizli testler.
Kullanim: python3 -I zor_kos.py <port> <etiket> [--n 3] [--efor none,high] [--paralel 4]
Sonuc: ~/.cache/qwen-kiyas/zor/sonuc/<etiket>/<gorev>/<efor>_<i>/{yanit.md,cozum.py,sonuc.json} + ozet.json
Yarida kalirsa yeniden calistir: sonuc.json olan ornekler atlanir.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

Z = Path.home() / ".cache/qwen-kiyas/zor"
PYTEST_PY = os.environ.get("ZOR_PYTEST_PY") or sys.executable  # gizli testleri kosan Python (pytest kurulu olmali)
AZAMI = {"none": 8192, "high": 32768}
DUSUNCE_BUTCESI = 20480  # high: dusunce en fazla 20K token, sonra kapanir -> cevaba (koda) >= 12K kalir
# none modunda 'dusunme' anahtarina uymayan modeller (Inkling-2) icin: bos = kapali (varsayilan davranis degismez)
NONE_BUTCE = os.environ.get("ZOR_NONE_DUSUNCE_BUTCESI", "")
SISTEM = ("Sen deneyimli bir Python geliştiricisisin. Görevi oku ve çözümü yaz. "
          "Yanıtının sonunda cozum.py dosyasının TAM içeriğini tek bir ```python kod bloğu içinde ver. "
          "Yalnız Python 3.11 standart kütüphanesini kullan.")

ap = argparse.ArgumentParser()
ap.add_argument("port"); ap.add_argument("etiket")
ap.add_argument("--n", type=int, default=3)
ap.add_argument("--efor", default="none,high")
ap.add_argument("--paralel", type=int, default=4)
ap.add_argument("--puanla", action="store_true", help="model cagirmadan kayitli cozumleri yeniden puanla")
a = ap.parse_args()
URL = f"http://127.0.0.1:{a.port}/v1"
OUT = Z / "sonuc" / a.etiket


def model_adi() -> str:
    with urllib.request.urlopen(f"{URL}/models", timeout=30) as y:
        return json.loads(y.read())["data"][0]["id"]


MODEL = None if a.puanla else model_adi()


def sor(gorev: str, efor: str) -> tuple[str, str, dict, float]:
    govde = {"model": MODEL, "messages": [{"role": "system", "content": SISTEM}, {"role": "user", "content": gorev}],
             "max_tokens": AZAMI[efor], "temperature": 0.6, "top_p": 0.95, "top_k": 20, "reasoning_effort": efor}
    if efor != "none":
        govde["thinking_token_budget"] = DUSUNCE_BUTCESI
    elif NONE_BUTCE:
        govde["thinking_token_budget"] = int(NONE_BUTCE)
        govde["chat_template_kwargs"] = {"reasoning_effort": "none"}
    istek = urllib.request.Request(f"{URL}/chat/completions", json.dumps(govde).encode(),
                                   {"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(istek, timeout=7200) as y:
        d = json.loads(y.read())
    m = d["choices"][0]["message"]
    u = d.get("usage", {})
    u["_bitis"] = d["choices"][0].get("finish_reason")
    return (m.get("content") or ""), (m.get("reasoning_content") or m.get("reasoning") or ""), u, time.time() - t


def kod_cikar(metin: str) -> str | None:
    bloklar = re.findall(r"```(?:python|py)?\s*\n(.*?)```", metin, re.S)
    return bloklar[-1] if bloklar else None


def test_kos(gdir: Path, kod: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="zor_") as td:
        t = Path(td)
        (t / "cozum.py").write_text(kod, encoding="utf-8")
        shutil.copy(gdir / "gizli_test.py", t / "gizli_test.py")
        shutil.copy(Z / "conftest.py", t / "conftest.py")  # test basina 10 sn (SIGALRM)
        env = {"PATH": "/usr/bin:/bin", "HOME": td, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0"}
        try:
            p = subprocess.run([PYTEST_PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line", "--junitxml", "j.xml",
                                "gizli_test.py"], cwd=td, env=env, capture_output=True, text=True, timeout=180)
            kuyruk = (p.stdout + p.stderr)[-1500:]
        except subprocess.TimeoutExpired:
            return {"gecen": 0, "toplam": None, "zaman_asimi": True, "kuyruk": "ZAMAN ASIMI (180 sn)"}
        try:
            r = ET.parse(t / "j.xml").getroot()
            ts = r if r.tag == "testsuite" else r.find("testsuite")
            toplam = int(ts.get("tests", 0))
            dusen = int(ts.get("failures", 0)) + int(ts.get("errors", 0)) + int(ts.get("skipped", 0))
            return {"gecen": toplam - dusen, "toplam": toplam, "zaman_asimi": False, "kuyruk": kuyruk}
        except Exception:
            return {"gecen": 0, "toplam": None, "zaman_asimi": False, "kuyruk": kuyruk}


def toplam_test(gdir: Path) -> int:
    """Referansla olculen test sayisi (cozum toplanamazsa payda)."""
    s = test_kos(gdir, (gdir / "referans.py").read_text(encoding="utf-8"))
    return s["toplam"] or 0


def is_(gorev_dir: Path, efor: str, i: int, payda: int) -> dict:
    d = OUT / gorev_dir.name / f"{efor}_{i}"
    if (d / "sonuc.json").exists():
        return json.loads((d / "sonuc.json").read_text())
    d.mkdir(parents=True, exist_ok=True)
    try:
        icerik, dusunce, u, sure = sor((gorev_dir / "gorev.md").read_text(encoding="utf-8"), efor)
    except Exception as h:
        r = {"gorev": gorev_dir.name, "efor": efor, "i": i, "hata": f"{type(h).__name__}: {h}"[:300]}
        (d / "sonuc.json").write_text(json.dumps(r, ensure_ascii=False))
        return r
    (d / "yanit.md").write_text(icerik, encoding="utf-8")
    if dusunce:
        (d / "dusunce.md").write_text(dusunce, encoding="utf-8")
    kod = kod_cikar(icerik)
    if kod is None:
        t = {"gecen": 0, "toplam": payda, "zaman_asimi": False, "kuyruk": "KOD BLOGU YOK"}
    else:
        (d / "cozum.py").write_text(kod, encoding="utf-8")
        t = test_kos(gorev_dir, kod)
    if not t["toplam"]:
        t["toplam"] = payda
    r = {"gorev": gorev_dir.name, "efor": efor, "i": i, "sure_sn": round(sure, 1),
         "tamamlama_token": u.get("completion_tokens"), "istem_token": u.get("prompt_tokens"),
         "dusunce_token": (u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
         "bitis": u.get("_bitis"),
         "gecen": t["gecen"], "toplam": t["toplam"], "oran": round(t["gecen"] / t["toplam"], 4) if t["toplam"] else 0,
         "tam_gecti": bool(t["toplam"]) and t["gecen"] == t["toplam"], "zaman_asimi": t["zaman_asimi"],
         "kuyruk": t["kuyruk"]}
    (d / "sonuc.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print(f"{time.strftime('%H:%M:%S')} {gorev_dir.name} {efor}#{i} {r['gecen']}/{r['toplam']} "
          f"{r['sure_sn']}sn {r['tamamlama_token']}tok", flush=True)
    return r


def yeniden_puanla(paydalar: dict) -> None:
    for f in sorted(OUT.glob("*/*/sonuc.json")):
        r = json.loads(f.read_text())
        if "hata" in r:
            continue
        kod = f.parent / "cozum.py"
        t = test_kos(Z / "gorevler" / r["gorev"], kod.read_text(encoding="utf-8")) if kod.exists() else \
            {"gecen": 0, "toplam": None, "zaman_asimi": False, "kuyruk": "KOD BLOGU YOK"}
        t["toplam"] = t["toplam"] or paydalar[r["gorev"]]
        r.update(gecen=t["gecen"], toplam=t["toplam"], oran=round(t["gecen"] / t["toplam"], 4),
                 tam_gecti=t["gecen"] == t["toplam"], zaman_asimi=t["zaman_asimi"], kuyruk=t["kuyruk"], yeniden_puanlandi=True)
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    oz = json.loads((OUT / "ozet.json").read_text())
    oz["sonuclar"] = [json.loads(f.read_text()) for f in sorted(OUT.glob("*/*/sonuc.json"))]
    (OUT / "ozet.json").write_text(json.dumps(oz, ensure_ascii=False, indent=1))
    print("YENIDEN PUANLANDI", a.etiket, flush=True)


gorevler = sorted(p for p in (Z / "gorevler").iterdir() if (p / "gorev.md").exists())
paydalar = {g.name: toplam_test(g) for g in gorevler}
if a.puanla:
    yeniden_puanla(paydalar)
    raise SystemExit(0)
isler = [(g, e, i) for e in a.efor.split(",") for g in gorevler for i in range(1, a.n + 1)]
print(f"{MODEL}: {len(gorevler)} gorev, {len(isler)} istek, paralel {a.paralel}", flush=True)
t0 = time.time()
with ThreadPoolExecutor(a.paralel) as h:
    sonuclar = list(h.map(lambda x: is_(x[0], x[1], x[2], paydalar[x[0].name]), isler))
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "ozet.json").write_text(json.dumps({"model": MODEL, "etiket": a.etiket, "sure_sn": round(time.time() - t0),
                                           "paydalar": paydalar, "sonuclar": sonuclar}, ensure_ascii=False, indent=1))
print("BITTI", round(time.time() - t0), "sn", flush=True)
