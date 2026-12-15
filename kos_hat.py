"""S4 (isler sirayla) + S5 (zor isler ayni anda) — gercek bir depoda "hat" betigiyle (hat_kiyas.py) kod yazdirma.
Kullanim: python3 -I kos_hat.py <port> <etiket> [S4] [S5] [TEK:<is>]

Yayin notu: olculen kosularda gorevler OZEL bir uretim deposundan alinmis gercek islerdir; gorev metinleri,
depo, taban commit'leri ve hat_kiyas.py bu depoda YOKTUR. Kendi isleriniz icin:
  HAT_GOREVLER_JSON  is listesi: {"S4": [["<ad>", "<no>", "<taban-commit>"], ...], "S5": [...]}
                     (yoksa S4/S5 atlanir, cikis kodu 0)
  HAT_GOREV_DIZIN    <ad>.md gorev dosyalari ('## Parça: yol1, yol2[:aralik], ...' satiri baglami verir)
  HAT_REPO           gorevlerin uygulandigi git deposu
  HAT_BETIK          hat betigi (varsayilan: <kok>/hat_kiyas.py)
  HAT_PY             hat betigini kosan Python (varsayilan: bu Python)
  HAT_TEST_DESEN     baglamdaki hangi yollar test sayilir (regex), HAT_TEST_ONEK: test yolundan atilan onek
"""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PORT, ETIKET = sys.argv[1], sys.argv[2]
SECIM = sys.argv[3:] or ["S4", "S5"]
K = Path(os.environ.get("KIYAS_KOK", str(Path.home() / ".cache/qwen-kiyas")))
G = Path(os.environ.get("HAT_GOREV_DIZIN", str(K / "hat_gorevler")))
GOREVLER_JSON = os.environ.get("HAT_GOREVLER_JSON", "")
REPO = os.environ.get("HAT_REPO", "")
BETIK = os.environ.get("HAT_BETIK", str(K / "hat_kiyas.py"))
HAT_PY = os.environ.get("HAT_PY", sys.executable)
TEST_DESEN = os.environ.get("HAT_TEST_DESEN", r"backend/tests/.*\.py$")
TEST_ONEK = os.environ.get("HAT_TEST_ONEK", "backend/")
PARALEL = int(os.environ.get("HAT_S5_PARALEL", "4"))

if not (GOREVLER_JSON and Path(GOREVLER_JSON).exists() and REPO):
    print("S4/S5 ATLANDI: HAT_GOREVLER_JSON ve HAT_REPO tanimli degil (gercek is gorevleri bu depoda yok)", flush=True)
    raise SystemExit(0)
_g = json.loads(Path(GOREVLER_JSON).read_text(encoding="utf-8"))
# (gorev dosyasi, is no, taban = isin baslangic commit'i)
S4 = [tuple(x) for x in _g.get("S4", [])]
S5 = [tuple(x) for x in _g.get("S5", [])]


def parca(gorev: Path) -> list[str]:
    satir = next(s for s in gorev.read_text(encoding="utf-8").splitlines() if s.startswith("## Parça"))
    return [y.strip() for y in satir.split(":", 1)[1].split(",") if y.strip()]


def kos(g: str, no: str, taban: str) -> dict:
    gorev = G / f"{g}.md"
    yollar = parca(gorev)  # buyuk dosyalar icin aralik gorev dosyasinda verilir: yol:1-80
    testler = [y.removeprefix(TEST_ONEK) for y in yollar if re.search(TEST_DESEN, y)]
    cmd = [HAT_PY, "-I", BETIK, "--is", no,
           "--dal", f"kiyas/{ETIKET}-{no}", "--gorev", str(gorev), "--baglam", *yollar, "--tur", "3"]
    if testler:
        cmd += ["--test", *testler]
    env = {**os.environ, "QWEN_URL": f"http://127.0.0.1:{PORT}/v1/chat/completions", "QWEN_TABAN": taban,
           "QWEN_REPO": REPO, "QWEN_KAYIT": str(K / "kayit" / ETIKET), "QWEN_WT_KOK": str(K / "wt" / ETIKET),
           "QWEN_YUVA": str(K / "yuva")}
    t = time.time()
    p = subprocess.run(cmd, env=env, capture_output=True, text=True, errors="replace")
    sure = round(time.time() - t)
    (K / "sonuc" / ETIKET).mkdir(parents=True, exist_ok=True)
    (K / "sonuc" / ETIKET / f"hat_{g}.log").write_text(p.stdout + p.stderr, encoding="utf-8")
    try:
        r = json.loads((K / "kayit" / ETIKET / no / "rapor.json").read_text())
    except Exception:
        r = {"durum": "rapor-yok", "tur": 0}
    return {"is": g, "durum": r.get("durum"), "tur": r.get("tur"), "sure_sn": sure, "kontroller": r.get("kontroller")}


ozet_yol = K / "sonuc" / ETIKET / "hat_ozet.json"
ozet = json.loads(ozet_yol.read_text()) if ozet_yol.exists() else {}
for sec in SECIM:
    if sec.startswith("TEK:"):
        x = next(i for i in S4 + S5 if i[0] == sec[4:])
        ozet[sec] = kos(*x)
        print(sec, json.dumps(ozet[sec], ensure_ascii=False), flush=True)
        ozet_yol.write_text(json.dumps(ozet, ensure_ascii=False, indent=1))
if "S4" in SECIM and S4:
    t = time.time()
    ozet["S4"] = [kos(*x) for x in S4]
    ozet["S4_toplam_sn"] = round(time.time() - t)
    print("S4", json.dumps(ozet["S4"], ensure_ascii=False), flush=True)
    ozet_yol.write_text(json.dumps(ozet, ensure_ascii=False, indent=1))
if "S5" in SECIM and S5:
    t = time.time()
    with ThreadPoolExecutor(PARALEL) as h:
        ozet["S5"] = list(h.map(lambda x: kos(*x), S5))
    ozet["S5_toplam_sn"] = round(time.time() - t)
    print("S5", json.dumps(ozet["S5"], ensure_ascii=False), flush=True)
    ozet_yol.write_text(json.dumps(ozet, ensure_ascii=False, indent=1))
