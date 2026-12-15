"""Qwen kiyasi canli izleme paneli — yalniz okur (loglar, sonuc JSON'lari, Splash /status).
Kullanim: python3 -I izleme.py  ->  http://127.0.0.1:8765
"""
import json, math, os, re, struct, subprocess, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

K = Path.home() / ".cache/qwen-kiyas"
_ev = lambda ad, v: os.environ.get(ad, v)
# HF onbellegi + Splash deposu: model.json'daki varsayilan HF yolu HUB'a tasinir (bos klasorle "silinmis model" denenebilir)
HUB_VARSAYILAN = Path.home() / ".cache/huggingface/hub"
HUB = Path(_ev("QWEN_HUB", str(HUB_VARSAYILAN)))
SPLASH_MODELLER = Path(_ev("QWEN_SPLASH_MODELLER", str(Path.home() / "Library/Application Support/Splash/models")))
PANEL_ADRES = _ev("QWEN_PANEL_ADRES", "127.0.0.1")
PANEL_PORT = int(_ev("QWEN_PANEL_PORT", "8765"))
PANEL_YENILE_SN = int(_ev("QWEN_PANEL_YENILE_SN", "5"))

# ---------- Model kayit defteri (TEK YER, kalici) ----------
# K/modeller.json: her model bir kayit. Elle duzenlenebilir; panel yalniz EKLER (yeni etiketleri kesfeder,
# bos alanlari doldurur), hicbir kaydi silmez ya da dolu alani ezmez.
KAYIT = K / _ev("QWEN_KAYIT_DOSYA", "modeller.json")
KALICI = K / _ev("QWEN_KALICI_DIZIN", "kalici")  # olculen meta (param, disk, ...) etiket basina; model silinince buradan
ZINCIR_LOG = K / _ev("QWEN_ZINCIR_LOG", "zincir_yeni.log")
ZINCIR_DESEN = re.compile(_ev("QWEN_ZINCIR_DESEN", r"zincir\S*\.sh"))  # kuyruktaki zincir surecleri (ps komut satiri)
KESIF_SN = int(_ev("QWEN_KESIF_SN", "30"))
OLAY_SAYISI = int(_ev("QWEN_OLAY_SAYISI", "30"))
ORNEK_SAYISI = int(_ev("QWEN_ORNEK_SAYISI", "3"))  # zor_kos / gorsel_kos varsayilan --n
EFORLAR = tuple(_ev("QWEN_EFORLAR", "none,high").split(","))
BENCH_ADIMLAR = tuple(_ev("QWEN_BENCH_ADIMLAR", "S1,S2,S3,S6").split(","))
HAT_GOREV_DIZIN = Path(_ev("HAT_GOREV_DIZIN", str(K / "hat_gorevler")))  # kos_hat.py ile ayni degisken
SON_SONUC_SAYISI = int(_ev("QWEN_SON_SONUC_SAYISI", "6"))
CANLI_LOG_SATIR = int(_ev("QWEN_CANLI_LOG_SATIR", "4"))

# ---------- Teknik karne ----------
# Kimlik + kaynak dosya eslemesi kayit defterinde; SAYILAR calisma aninda dosyalardan olculur.
HAT_MODEL = _ev("HAT_MODEL", "ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF:IQ3_XXS")  # 8000 hattindaki model (zincir betikleriyle ayni degisken)
PREFILL_ESIK_TOKEN = int(_ev("QWEN_PREFILL_ESIK_TOKEN", "30000"))  # prefill hizi yalniz bundan buyuk, onbelleksiz, yalniz-kosan isteklerden okunur
KARNE_YENILE_SN = int(_ev("QWEN_KARNE_YENILE_SN", "60"))

# Ilk acilista K/modeller.json yoksa bu tohumdan yazilir (eski KARNE_MODELLER + GORSEL/ZOR listeleri + ETIKETLER).
# Sonrasinda gercek kaynak dosyadir; burayi degistirmek mevcut defteri DEGISTIRMEZ.
# Alanlar: etiket, ad, kimlik, aile (param olcumu), motor (Splash surumu), zor_serve_log, bench (sonuc/<x>/ozet.json),
# prefill_log (K'ya gore), hat (sonuc/<x>/hat_ozet.json; bos ise bench, o da yoksa etiket), karne (teknik karnede satir),
# zor_efor (kosulan eforlar), kaynak (tohum | otomatik | elle)
_FN = "ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF"
_TOHUM = [dict(zip(("etiket", "ad", "kimlik", "aile", "motor", "zor_serve_log", "bench", "prefill_log", "hat", "karne"), x)) for x in [
    ("flash_iq3xxs_180", "Flash-Next IQ3_XXS", f"{_FN}:IQ3_XXS", "Qwen3.8-Flash-Next", "1.8.0",
     "zor/serve_flash_iq3xxs_180.log", "splash180_iq3", "iq3_8000_v180.log", None, True),
    ("flash_iq3xxs", "Flash-Next IQ3_XXS", f"{_FN}:IQ3_XXS", "Qwen3.8-Flash-Next", "1.7.8",
     "zor/serve_iq3.log", "flash_iq3xxs", "iq3_serve.log", "flash_iq3xxs", True),
    ("q2_0", "Flash-Next Q2_0", f"{_FN}:Q2_0", "Qwen3.8-Flash-Next", "1.7.8",
     "zor/serve_q2_0_arsiv.log", "q2_0", "q2_0_serve.log", "q2_0", True),
    ("swift_iq3s", "Swift Qwen4 IQ3_S", "ukisai/Swift-Qwen4-35B-A3B-GSQ-RCO-GGUF:IQ3_S", "Qwen4-35B-A3B", "1.8.0",
     "zor/serve_swift_iq3s.log", "swift_iq3s", "swift_bench_serve.log", None, True),
    ("qwen4_rco_iq3_s", "Qwen4 GSQ-RCO IQ3_S", "ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF:IQ3_S", "Qwen4-35B-A3B", "1.8.0",
     "zor/serve_qwen4_rco_iq3_s.log", None, None, None, True),
    ("qwen4_rco_iq3_xxs", "Qwen4 GSQ-RCO IQ3_XXS", "ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF:IQ3_XXS", "Qwen4-35B-A3B", "1.8.0",
     "zor/serve_qwen4_rco_iq3_xxs.log", None, None, None, True),
    ("qwen4_6bit", "Qwen4 6-bit MLX", "mlx-community/Qwen4-35B-A3B-6bit", "Qwen4-35B-A3B", "1.7.8",
     "zor/serve_6bit.log", "resmi_6bit", "6bit_bench_serve.log", "resmi_6bit", True),
    ("quasar_iq3s", "QUASAR Qwen4 IQ3_S", "QUASAR-QAT/Qwen4-35B-A3B-GGUF:IQ3_S", "Qwen4-35B-A3B", "1.8.1",
     "zincir_quasar_iq3s_serve.log", "quasar_iq3s", "zincir_quasar_iq3s_serve.log", None, True),
    ("fable5_q4km", "Fable-5 Kod Qwen4 Q4_K_M", "banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF:Q4_K_M (+Unsloth PLE)", "Qwen4-35B-A3B", "1.8.1",
     "zincir_fable5_q4km_serve.log", "fable5_q4km", "zincir_fable5_q4km_serve.log", None, True),
    ("inkling2mini_q4km", "Inkling-2-Mini Q4_K_M", "unsloth/Inkling-2-Mini-GGUF:UD-Q4_K_M", "Inkling-2-Mini", "1.8.1",
     "zincir_inkling2mini_q4km_serve.log", "inkling2mini_q4km", "zincir_inkling2mini_q4km_serve.log", "inkling2mini_q4km", True),
    ("minicpm5_q4km", "MiniCPM5 15B-A2.5B Q4_K_M", "openbmb/MiniCPM5-15B-A2.5B-GGUF:Q4_K_M", "MiniCPM5-15B-A2.5B", "1.8.1",
     "zincir_minicpm5_q4km_serve.log", "minicpm5_q4km", "zincir_minicpm5_q4km_serve.log", None, True),
    # karnede olmayan (eski ETIKETLER / zor / gorsel listelerinden ve sonuc klasorlerinden)
    ("heretic", "Qwen4 Heretic Q4_K_M", "synthetic0x/Qwen4-35B-A3B-Heretic-GGUF:Q4_K_M", "Qwen4-35B-A3B", None,
     None, "heretic", None, "heretic", False),
    ("heretic_s2", "Qwen4 Heretic Q4_K_M · S2 tekrarı", "synthetic0x/Qwen4-35B-A3B-Heretic-GGUF:Q4_K_M", "Qwen4-35B-A3B", None,
     None, "heretic_s2", None, None, False),
    ("inkling2mini_q4km_b1024", "Inkling-2-Mini Q4_K_M · none düşünce tavanı 1024", "unsloth/Inkling-2-Mini-GGUF:UD-Q4_K_M", "Inkling-2-Mini", "1.8.1",
     "zincir_inkling2mini_q4km_b1024_serve.log", None, None, None, False),
    ("inkling2mini_q4km_b2048", "Inkling-2-Mini Q4_K_M · none düşünce tavanı 2048", "unsloth/Inkling-2-Mini-GGUF:UD-Q4_K_M", "Inkling-2-Mini", "1.8.1",
     "zincir_inkling2mini_q4km_b2048_serve.log", None, None, None, False),
    ("splash178_iq3", "Flash-Next IQ3_XXS · hız ölçümü (Splash 1.7.8)", f"{_FN}:IQ3_XXS", "Qwen3.8-Flash-Next", "1.7.8",
     None, "splash178_iq3", None, None, False),
    ("splash180_iq3_b", "Flash-Next IQ3_XXS · hız ölçümü tekrarı (Splash 1.8.0)", f"{_FN}:IQ3_XXS", "Qwen3.8-Flash-Next", "1.8.0",
     None, "splash180_iq3_b", None, None, False),
    ("splash181_iq3", "Flash-Next IQ3_XXS · bench (Splash 1.8.1)", f"{_FN}:IQ3_XXS", "Qwen3.8-Flash-Next", "1.8.1",
     None, "splash181_iq3", None, None, False),
]]
for _m in _TOHUM:
    if _m["etiket"] == "fable5_q4km":  # Splash deposu yerel yolu, bench ozet.json 'yerel/fable5-q4km' adini tutar
        _m["kimlik_takma"] = ["yerel/fable5-q4km", str(K / "yerel/fable5_q4km/Qwen4-35B-A3B-Fable-5-Q4_K_M-PLE.gguf")]
    _m.update(kaynak="tohum", zor_efor=["none"] if re.search(r"_b\d+$", _m["etiket"]) else list(EFORLAR))


def oku_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def motor(port: int) -> dict:
    d = {"port": port, "durum": "kapalı", "canli": []}
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/status", timeout=3) as y:
            s = json.loads(y.read())
        d.update(durum="hazır" if s.get("ready") else "yükleniyor",
                 model=s.get("memory_plan", {}).get("model", {}).get("model_name", "?"),
                 bellek_baskisi=s.get("memory_pressure"), isi=s.get("thermal_state"),
                 bekleyen=s.get("admission", {}).get("waiting", 0),
                 canli=[{"id": r.get("id"), "faz": r.get("phase"), "uretilen": r.get("generated_tokens", 0),
                         "sinir": r.get("max_new_tokens"), "yas_sn": round((r.get("age_ms") or 0) / 1000)}
                        for r in s.get("active_requests") or []])
    except Exception:
        if subprocess.run(["pgrep", "-f", f"server.server.*--port {port}"], capture_output=True).returncode == 0:
            d["durum"] = "açılıyor"
        elif subprocess.run(["pgrep", "-f", f"launcher.py serve.*--port {port}"], capture_output=True).returncode == 0:
            d["durum"] = "yükleniyor"; d["model"] = "indiriliyor / kuruluyor"
    return d


def etkin_isler() -> list[str]:
    out = subprocess.run(["pgrep", "-fl", "hat_kiyas.py"], capture_output=True, text=True).stdout
    return sorted({m.group(1) for m in re.finditer(r"--is (\S+)", out)})


# ---------- Ortak okuyucular ----------
_JSON_ONB: dict = {}


def oku_json_onb(p: Path):
    """(mtime, boyut) anahtarli JSON okuma — sonuc.json'lar her yenilemede taranir, yalniz degisen yeniden okunur."""
    try:
        st = p.stat()
    except OSError:
        return None
    a = (st.st_mtime_ns, st.st_size)
    if (o := _JSON_ONB.get(p)) and o[0] == a:
        return o[1]
    d = oku_json(p)
    _JSON_ONB[p] = (a, d)
    return d


def _yaz_atomik(p: Path, veri) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    gec = p.with_name(p.name + ".yaziliyor")
    gec.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(gec, p)


def satirlar(p: Path) -> list[str]:
    try:
        return p.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def gorev_listesi(kok: Path) -> list[str]:
    return sorted(d.name for d in kok.iterdir() if (d / "gorev.md").exists()) if kok.exists() else []


ZOR_SONUC = K / "zor" / "sonuc"
GORSEL_SONUC = K / "gorsel" / "sonuc"


# ---------- Kayit defteri ----------
_kayit_kilit = threading.Lock()
_kayit = {"anahtar": None, "liste": [], "hata": None}
_ETIKET = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")


def kayit_oku() -> list[dict]:
    """K/modeller.json. Yoksa tohumdan yazilir. Dosya bozuksa (elle duzenleme) son gecerli liste kullanilir, dosyaya DOKUNULMAZ."""
    with _kayit_kilit:
        if not KAYIT.exists():
            _yaz_atomik(KAYIT, {"not": "Model kayit defteri (izleme.py). Elle duzenlenebilir; panel yalniz ekler, silmez.",
                                "modeller": _TOHUM})
        try:
            st = KAYIT.stat()
            anahtar = (st.st_mtime_ns, st.st_size)
        except OSError:
            return list(_kayit["liste"])
        if anahtar != _kayit["anahtar"]:
            d = oku_json(KAYIT)
            if isinstance(d, dict) and isinstance(d.get("modeller"), list):
                _kayit.update(anahtar=anahtar, liste=[m for m in d["modeller"] if isinstance(m, dict) and m.get("etiket")], hata=None)
            else:
                _kayit["hata"] = f"{KAYIT.name} okunamadı (JSON bozuk) — son geçerli liste gösteriliyor"
        return list(_kayit["liste"])


def _ad_turet(e: str, kimlik: str | None, kayit: list[dict]) -> tuple[str, dict | None]:
    """Gorunen ad: bilinen bir etiketin uzantisiysa '<ata ad> · <ek>', degilse kimlikten, o da yoksa etiket."""
    ata = max((m for m in kayit if e.startswith(m["etiket"] + "_")), key=lambda m: len(m["etiket"]), default=None)
    if ata:
        return f'{ata.get("ad") or ata["etiket"]} · {e[len(ata["etiket"]) + 1:]}', ata
    if kimlik and not kimlik.startswith("/"):
        return re.sub(r"-GGUF\b", "", kimlik.rsplit("/", 1)[-1]).replace(":", " "), None
    return e, None


_kesif = {"t": 0.0}


def kesif() -> None:
    """Yeni etiketleri zincir logundan ve sonuc klasorlerinden bulup deftere EKLER; bos alanlari doldurur. Silmez, ezmez."""
    if time.time() - _kesif["t"] < KESIF_SN:
        return
    _kesif["t"] = time.time()
    kayit = kayit_oku()
    bulunan: dict[str, dict] = {}

    def aday(e: str, **alan):
        if _ETIKET.match(e):
            b = bulunan.setdefault(e, {})
            for k, v in alan.items():
                if v is not None and b.get(k) is None:
                    b[k] = v

    for s in satirlar(ZINCIR_LOG):
        if m := re.match(r"^\S+ \S+ basladi: (.*)$", s):
            motor_s = (x.group(1) if (x := re.search(r"\(splash Splash ([\d.]+)\)", s)) else None)
            govde = re.sub(r"\s*\(.*\)\s*$", "", m.group(1)).split()
            for tok in govde:
                if "=" in tok:
                    kim, e = tok.rsplit("=", 1)
                    aday(e, kimlik=kim, motor=motor_s, karne=True)
            if govde and "=" not in govde[0]:
                aday(govde[0])
        elif m := re.match(r"^\S+ \S+ (\S+) (?:bench|zor|gorsel|hat) (?:basladi|bitti|puanlandi)\b", s):
            aday(m.group(1))
    for kok in (K / "sonuc", ZOR_SONUC, GORSEL_SONUC):
        if kok.exists():
            for d in kok.iterdir():
                if d.is_dir() and not d.name.startswith(("_", ".")):
                    aday(d.name)
    if not bulunan:
        return
    with _kayit_kilit:  # yazmadan hemen once dosyayi yeniden oku (elle duzenleme ile yarismamak icin)
        d = oku_json(KAYIT)
        if not (isinstance(d, dict) and isinstance(d.get("modeller"), list)):
            return
        liste = d["modeller"]
        etiketler = {m.get("etiket"): m for m in liste}
        kapsanan = set(etiketler) | {m.get(k) for m in liste for k in ("bench", "hat") if m.get(k)}
        degisti = False
        for e, alan in bulunan.items():
            if e in etiketler:  # var olan kayit: yalniz BOS alanlari doldur
                m = etiketler[e]
                for k in ("kimlik", "motor"):
                    if alan.get(k) and not m.get(k):
                        m[k] = alan[k]; degisti = True
                continue
            if e in kapsanan:  # baska bir kaydin bench/hat klasoru
                continue
            ozet_model = (oku_json(K / "sonuc" / e / "ozet.json") or {}).get("model")
            kimlik = alan.get("kimlik") or ozet_model
            ad, ata = _ad_turet(e, kimlik, liste)
            serve = f"zincir_{e}_serve.log"
            yeni = {"etiket": e, "ad": ad, "kimlik": kimlik or (ata or {}).get("kimlik"), "aile": (ata or {}).get("aile"),
                    "motor": alan.get("motor") or (ata or {}).get("motor"),
                    "zor_serve_log": serve if (K / serve).exists() else None, "bench": None,
                    "prefill_log": serve if (K / serve).exists() else None, "hat": None,
                    "karne": bool(alan.get("karne")),
                    "zor_efor": ["none"] if re.search(r"_b\d+$", e) else list(EFORLAR),
                    "kaynak": "otomatik", "eklendi": time.strftime("%Y-%m-%d %H:%M:%S")}
            liste.append(yeni); etiketler[e] = yeni; kapsanan.add(e); degisti = True
        if degisti:
            _yaz_atomik(KAYIT, d)
            _kayit["anahtar"] = None  # bir sonraki okumada tazele


def kayit_bul(e: str) -> dict | None:
    return next((m for m in kayit_oku() if m["etiket"] == e), None)


def _var_log(m: dict, alan: str) -> str | None:
    """Kayittaki log yolu; bos ise zincir_<etiket>_serve.log (varsa)."""
    if m.get(alan):
        return m[alan]
    v = f'zincir_{m["etiket"]}_serve.log'
    return v if (K / v).exists() else None


def _bench_ad(m: dict) -> str | None:
    if m.get("bench"):
        return m["bench"]
    return m["etiket"] if (K / "sonuc" / m["etiket"] / "ozet.json").exists() else None


def _hat_ozet(m: dict) -> tuple[dict | None, str | None]:
    for x in (m.get("hat"), m.get("bench"), m["etiket"]):
        if x and (h := oku_json_onb(K / "sonuc" / x / "hat_ozet.json")):
            return h, x
    return None, None


# ---------- Kalici anlik goruntu (model silinince meta kaybolmasin) ----------
KALICI_ALANLAR = ("param", "disk_gb", "log", "uretim", "prefill")
_kalici_kilit = threading.Lock()


def _bos(v) -> bool:
    return v is None or v == {} or v == []


def kalici_birlestir(e: str, canli: dict) -> dict:
    """Dolu canli degerleri K/kalici/<etiket>.json'a yazar; bos canli degerleri oradan doldurur (m['arsiv'] = doldurulan alanlar).
    param: kendi GGUF'undan olculen (devralindi=False), aileden devralinandan ustundur."""
    p = KALICI / f'{re.sub(r"[^A-Za-z0-9_.-]", "_", e)}.json'
    with _kalici_kilit:
        eski = oku_json(p) or {}
        alan = dict(eski.get("alanlar") or {})
        for k in KALICI_ALANLAR:
            v = canli.get(k)
            if _bos(v):
                continue
            if k == "param" and v.get("devralindi") and alan.get("param") and not alan["param"].get("devralindi"):
                continue
            alan[k] = v
        if alan != (eski.get("alanlar") or {}):
            _yaz_atomik(p, {"etiket": e, "guncellendi": time.strftime("%Y-%m-%d %H:%M:%S"), "alanlar": alan})
    arsiv = []
    for k in KALICI_ALANLAR:
        v, a = canli.get(k), alan.get(k)
        if _bos(a):
            continue
        if _bos(v) or (k == "param" and v.get("devralindi") and not a.get("devralindi")):
            canli[k] = a; arsiv.append(k)
    canli["arsiv"] = arsiv
    return canli


def kalici_guc(e: str, canli: list | None) -> tuple[list | None, bool]:
    """Enerji olcumleri de kalicidir: powermetrics dosyasi yeniden baslayinca eski pencereler olculemez.
    Canli olcum kaynak ('zor test', 'görsel test', 'hız testi') bazinda arsivle birlesir; canli olanin ustunlugu var."""
    p = KALICI / f'{re.sub(r"[^A-Za-z0-9_.-]", "_", e)}.json'
    with _kalici_kilit:
        eski = oku_json(p) or {}
        alan = dict(eski.get("alanlar") or {})
        arsiv = {x["kaynak"]: x for x in alan.get("guc") or []}
        for x in canli or []:
            arsiv[x["kaynak"]] = x
        if (yeni := list(arsiv.values())) != (alan.get("guc") or []) and yeni:
            alan["guc"] = yeni
            _yaz_atomik(p, {"etiket": e, "guncellendi": time.strftime("%Y-%m-%d %H:%M:%S"), "alanlar": alan})
    canli_k = {x["kaynak"] for x in canli or []}
    ek = [x for x in alan.get("guc") or [] if x["kaynak"] not in canli_k]
    return ((canli or []) + ek or None), bool(ek)


# ---------- Sonuc ozetleri ----------
def zor_efor_ozet(e: str) -> dict:
    """zor/sonuc/<e>/*/<efor>_*/sonuc.json -> efor: {n, test, tam, tok, dk} (yalniz puanlanmis = 'gecen' olanlar)."""
    r = {}
    for efor in EFORLAR:
        ss = [x for f in ZOR_SONUC.glob(f"{e}/*/{efor}_*/sonuc.json") if (x := oku_json_onb(f)) and "gecen" in x]
        r[efor] = ({"n": len(ss), "test": round(100 * sum(x["gecen"] for x in ss) / max(1, sum(x["toplam"] for x in ss)), 1),
                    "tam": sum(bool(x.get("tam_gecti")) for x in ss),
                    "tok": round(sum(x.get("tamamlama_token") or 0 for x in ss) / len(ss)),
                    "dk": round(sum(x.get("sure_sn") or 0 for x in ss) / len(ss) / 60, 1)} if ss else None)
    return r


def gorsel_efor_ozet(e: str) -> dict:
    r = {"biten": 0}
    for f in GORSEL_SONUC.glob(f"{e}/*/*/sonuc.json"):
        x = oku_json_onb(f) or {}
        r["biten"] += 1
        if "puan" in x and x.get("tur"):
            r.setdefault(x["tur"], {}).setdefault(f.parent.name.split("_")[0], []).append(float(x["puan"]))
    for tur in ("svg", "html"):
        if tur in r:
            r[tur] = {ef: {"n": len(v), "puan": round(sum(v) / len(v), 2), "tam": sum(p >= 0.99 for p in v)} for ef, v in r[tur].items()}
    return r


def _dogru(v) -> bool | None:
    if isinstance(v, bool):
        return v
    if isinstance(v, str) and (m := re.match(r"^(\d+)/(\d+)$", v)):
        return m.group(1) == m.group(2)
    return None


def bench_ozet(m: dict) -> dict:
    b = oku_json_onb(K / "sonuc" / (_bench_ad(m) or m["etiket"]) / "ozet.json") or {}
    r = {"klasor": _bench_ad(m)}
    if s := b.get("S1"):
        r["S1"] = {"hata": True} if "hata" in s else {"tek": s.get("tek_tok_s"), "dort": s.get("dort_toplam_tok_s")}
    for k in ("S2", "S3"):
        if s := b.get(k):
            r[k] = {"hata": True} if "hata" in s else {"sure": s.get("sure_sn"), "dogru": s.get("dogru"), "ok": _dogru(s.get("dogru")),
                                                         "istem": s.get("istem_token")}
    if s := b.get("S6"):
        r["S6"] = {"hata": True} if "hata" in s else {"kopya": s.get("kopya_harfiyen"), "cokus": s.get("cokus_olan"), "cjk": s.get("cjk_olan")}
    return r


def hat_ozet(m: dict) -> dict | None:
    h, klasor = _hat_ozet(m)
    if not h:
        return None
    r = {"klasor": klasor}
    for k in ("S4", "S5"):
        if isler := h.get(k):
            r[k] = {"gecen": sum(i.get("durum") == "hazir" for i in isler), "toplam": len(isler),
                    "sure": h.get(f"{k}_toplam_sn"), "tur": sum(i.get("tur") or 0 for i in isler)}
    return r


_enerji = {"t": 0.0, "v": {}}
_enerji_kilit = threading.Lock()


def enerji_tum() -> dict:
    """Tum kayitli modeller icin guc_model_enerji (KARNE_YENILE_SN onbellekli)."""
    with _enerji_kilit:
        if time.time() - _enerji["t"] > KARNE_YENILE_SN:
            kayit = kayit_oku()
            paralel = ((oku_json(K / "zor" / "kosu_ayarlari.json") or {}).get("istek") or {}).get("paralel")
            _enerji["v"] = guc_model_enerji([(m["etiket"], m.get("kimlik")) for m in kayit], paralel,
                                            {m["etiket"]: _var_log(m, "zor_serve_log") for m in kayit})
            _enerji["t"] = time.time()
        return _enerji["v"]


# ---------- Zincir: su an, zaman cizelgesi, kuyruk ----------
_ZAMAN = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (.*)$")
FAZ_ADI = {"bench": "Hız testi (bench)", "zor": "Zor kod testi", "gorsel": "Görsel test", "hat": "Gerçek işler (hat)"}


def zincir_olaylari() -> list[tuple[float, str, str]]:
    dt = __import__("datetime").datetime
    r = []
    for s in satirlar(ZINCIR_LOG):
        if m := _ZAMAN.match(s):
            try:
                r.append((dt.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").timestamp(), m.group(1), m.group(2).strip()))
            except ValueError:
                continue
    return r


def zincir_surecleri() -> list[dict]:
    r = []
    for s in komut("ps", "-axo", "pid=,etime=,command=").splitlines():
        p = s.split(None, 2)
        if len(p) == 3 and (m := ZINCIR_DESEN.search(p[2])) and not p[2].startswith(("ps ", "pgrep ")):
            arg = p[2][m.end():].strip()
            r.append({"pid": int(p[0]), "sure": p[1], "betik": m.group(0).rsplit("/", 1)[-1], "arg": arg[:200]})
    return r


def _ad(e: str, kayit: list[dict]) -> str:
    return next((m.get("ad") or e for m in kayit if m["etiket"] == e), e)


def olay_metni(metin: str, kayit: list[dict]) -> tuple[str, str]:
    """Ham log satiri -> (okunur metin, tur: hata|zincir|basla|bitti|bilgi)."""
    if m := re.match(r"^basladi: (.*)$", metin):
        govde = re.sub(r"\s*\(.*\)\s*$", "", m.group(1)).split()
        ek = (x.group(1) if (x := re.search(r"\(([^()]*)\)\s*$", m.group(1))) else "")
        ets = [t.rsplit("=", 1)[1] if "=" in t else t for t in govde]
        if govde and "=" not in govde[0]:
            ets = [ets[0]]; ek = " ".join(govde[1:]) or ek
        return f'Zincir başladı: {", ".join(_ad(e, kayit) for e in ets)}{" — " + ek if ek else ""}', "zincir"
    if metin.startswith("BITTI"):
        return "Zincir bitti" + (f' ({_ad(x.group(1), kayit)})' if (x := re.search(r"\((\S+)\)", metin)) else ""), "zincir"
    if m := re.match(r"^HATA: (\S+) (cevrimdisi )?acilmadi(.*)$", metin):
        return f'✗ HATA: {_ad(m.group(1), kayit)} {"çevrimdışı " if m.group(2) else ""}açılamadı{m.group(3)}', "hata"
    if metin.startswith("HATA"):
        return "✗ " + metin, "hata"
    if m := re.match(r"^(\S+) (bench|zor|gorsel|hat) basladi$", metin):
        return f"{_ad(m.group(1), kayit)} · {FAZ_ADI[m.group(2)]} başladı", "basla"
    if m := re.match(r"^(\S+) (bench|zor|gorsel|hat) bitti \((\d+)\)$", metin):
        ok = m.group(3) == "0"
        return (f'{_ad(m.group(1), kayit)} · {FAZ_ADI[m.group(2)]} bitti {"✓" if ok else "✗ (çıkış kodu " + m.group(3) + ")"}',
                "bitti" if ok else "hata")
    if m := re.match(r"^(\S+) (zor|gorsel) puanlandi \((\d+)\)$", metin):
        ok = m.group(3) == "0"
        return (f'{_ad(m.group(1), kayit)} · {FAZ_ADI[m.group(2)]} yeniden puanlandı {"✓" if ok else "✗ (çıkış kodu " + m.group(3) + ")"}',
                "bilgi" if ok else "hata")
    if m := re.match(r"^(\S+) cozuldu/acildi$", metin):
        return f"{_ad(m.group(1), kayit)} çözüldü / indirildi ✓", "bilgi"
    if m := re.match(r"^(\d+) kapandi$", metin):
        return f":{m.group(1)} kapatıldı", "bilgi"
    if m := re.match(r"^(\d+) GERI ACIK$", metin):
        return f":{m.group(1)} hat modeli yeniden açık ✓", "bilgi"
    return metin, "bilgi"


def faz_ilerleme(m: dict, faz: str, t0: float) -> dict:
    """Fazin sonuc dosyalarindan ilerleme: biten / hedef, bu kosuda yeni biten (hiz) ve son sonuclar."""
    e = m["etiket"]
    son = []
    if faz in ("zor", "gorsel"):
        kok = ZOR_SONUC if faz == "zor" else GORSEL_SONUC
        gorev = len(gorev_listesi(K / faz / "gorevler"))
        eforlar = (m.get("zor_efor") or list(EFORLAR)) if faz == "zor" else list(EFORLAR)
        hedef = gorev * ORNEK_SAYISI * len(eforlar)
        fs = [(f, f.stat().st_mtime) for f in kok.glob(f"{e}/*/*/sonuc.json")]
        biten, yeni = len(fs), [x for x in fs if x[1] >= t0]
        for f, t in sorted(yeni, key=lambda x: x[1], reverse=True)[:SON_SONUC_SAYISI]:
            x = oku_json_onb(f) or {}
            r = {"saat": time.strftime("%H:%M:%S", time.localtime(t)), "gorev": f.parts[-3], "deneme": f.parent.name,
                 "sure": x.get("sure_sn"), "tok": x.get("tamamlama_token"), "kesildi": x.get("bitis") == "length"}
            if faz == "zor":
                r.update(sonuc=f'{x.get("gecen")}/{x.get("toplam")}', ok=bool(x.get("tam_gecti")), kismi=bool(x.get("gecen")))
            elif "puan" in x:
                r.update(sonuc=f'{x["puan"]:.2f}', ok=x["puan"] >= 0.99, kismi=x["puan"] > 0)
            else:
                r.update(sonuc="hata", ok=False, kismi=False)
            son.append(r)
        yeni_n = len(yeni)
    elif faz == "hat":
        hedef = len(list(HAT_GOREV_DIZIN.glob("*.md")))
        fs = [(f, f.stat().st_mtime) for f in (K / "sonuc" / e).glob("hat_*.log") if f.stat().st_mtime >= t0]
        biten = yeni_n = len(fs)
        h = oku_json_onb(K / "sonuc" / e / "hat_ozet.json") or {}
        hp = K / "sonuc" / e / "hat_ozet.json"
        if hp.exists() and hp.stat().st_mtime >= t0:
            for k in ("S5", "S4"):
                for i in h.get(k) or []:
                    son.append({"saat": "", "gorev": f'{k} · {i.get("is")}', "deneme": f'{i.get("tur")} tur', "sure": i.get("sure_sn"),
                                "sonuc": "hazır" if i.get("durum") == "hazir" else "başarısız", "ok": i.get("durum") == "hazir", "kismi": False})
            son = son[:SON_SONUC_SAYISI]
    else:  # bench
        hedef = len(BENCH_ADIMLAR)
        p = K / "sonuc" / e / "ozet.json"
        b = (oku_json_onb(p) or {}) if p.exists() and p.stat().st_mtime >= t0 else {}
        biten = yeni_n = sum(1 for k in BENCH_ADIMLAR if k in b)
    gecen = time.time() - t0
    kalan = (hedef - biten) / (yeni_n / gecen) if yeni_n and gecen > 0 and hedef > biten else None
    return {"biten": biten, "hedef": hedef, "yeni": yeni_n, "kalan_sn": round(kalan) if kalan is not None else None, "son": son}


FAZ_CANLI_LOG = {"zor": "zor/zor_kosu_{e}.log", "gorsel": "gorsel/kos_{e}.log", "hat": "zincir_{e}_hat.log", "bench": "zincir_{e}_bench.log"}


def simdi_durumu(kayit: list[dict]) -> dict:
    olaylar = zincir_olaylari()
    surecler = zincir_surecleri()
    bas_i = max((i for i, (_, _, x) in enumerate(olaylar) if x.startswith("basladi:")), default=None)
    etkin = bas_i is not None and not any(x.startswith("BITTI") for _, _, x in olaylar[bas_i + 1:])
    r = {"etkin": etkin, "yarim": etkin and not surecler, "kuyruk": surecler, "hat_isleri": etkin_isler()}
    if bas_i is not None:
        t, ts, x = olaylar[bas_i]
        r["zincir"] = {"basladi": ts, "gecen_sn": round(time.time() - t), "metin": olay_metni(x, kayit)[0]}
        govde = re.sub(r"\s*\(.*\)\s*$", "", x[len("basladi:"):]).split()
        plan = [g.rsplit("=", 1)[1] for g in govde if "=" in g] or govde[:1]
        sonra = olaylar[bas_i + 1:]
        adimlar = []
        for e in plan:
            biten = [m.group(1) for _, _, y in sonra if (m := re.match(rf"^{re.escape(e)} (\w+) bitti \(0\)$", y))]
            hatali = [m.group(1) for _, _, y in sonra if (m := re.match(rf"^{re.escape(e)} (\w+) bitti \([1-9]\d*\)$", y))]
            acilmadi = any(re.match(rf"^HATA: {re.escape(e)} cevrimdisi acilmadi", y) for _, _, y in sonra)
            adimlar.append({"etiket": e, "ad": _ad(e, kayit), "biten": biten, "hatali": hatali, "acilmadi": acilmadi})
        r["zincir"]["plan"] = adimlar
    # son acilan faz (acik ya da bitmis): etkin zincirde su anki, bostayken en son biten
    acik, son_faz = {}, None
    for t, ts, x in olaylar:
        if m := re.match(r"^(\S+) (bench|zor|gorsel|hat) (basladi|bitti)(?: \((\d+)\))?$", x):
            k = (m.group(1), m.group(2))
            if m.group(3) == "basladi":
                acik[k] = t; son_faz = {"etiket": k[0], "faz": k[1], "t0": t, "acik": True}
            elif k in acik:
                b = acik.pop(k)
                if son_faz and (son_faz["etiket"], son_faz["faz"]) == k:
                    son_faz.update(acik=False, bitis=t, sure_sn=round(t - b), rc=int(m.group(4) or 0))
    if son_faz:
        mk = next((m for m in kayit if m["etiket"] == son_faz["etiket"]), {"etiket": son_faz["etiket"]})
        canli = son_faz["acik"] and etkin
        son_faz.update(ad=mk.get("ad") or son_faz["etiket"], faz_adi=FAZ_ADI[son_faz["faz"]], canli=canli,
                       gecen_sn=round(time.time() - son_faz["t0"]) if canli else son_faz.get("sure_sn"),
                       basladi=time.strftime("%d.%m %H:%M", time.localtime(son_faz["t0"])),
                       **faz_ilerleme(mk, son_faz["faz"], son_faz["t0"]))
        if not canli:
            son_faz["kalan_sn"] = None
        log = K / FAZ_CANLI_LOG[son_faz["faz"]].format(e=son_faz["etiket"])
        son_faz["log"] = [s[:220] for s in satirlar(log) if s.strip()][-CANLI_LOG_SATIR:]
        son_faz["log_dosya"] = str(log.relative_to(K))
    r["faz"] = son_faz
    if etkin and olaylar:
        r["son_olay"] = {"saat": olaylar[-1][1], "metin": olay_metni(olaylar[-1][2], kayit)[0]}
    elif olaylar:
        t, ts, x = olaylar[-1]
        r["son_olay"] = {"saat": ts, "metin": olay_metni(x, kayit)[0], "once_sn": round(time.time() - t)}
    return r


def zaman_cizelgesi(kayit: list[dict]) -> list[dict]:
    r = []
    for t, ts, x in olaylar[-OLAY_SAYISI:][::-1] if (olaylar := zincir_olaylari()) else []:
        metin, tur = olay_metni(x, kayit)
        r.append({"zaman": ts, "metin": metin, "tur": tur, "ham": x})
    return r


_hiz = {}


def hiz_ekle(m: dict) -> None:
    """Motorun canli token/s'i: iki yenileme arasinda ayni isteklerin uretilen token farki (>= 2 sn aralik)."""
    simdi = time.time()
    cur = {r["id"]: r["uretilen"] for r in m.get("canli") or []}
    o = _hiz.get(m["port"])
    if o and simdi - o["t"] < 2:
        m["tok_s"] = o.get("tok_s")
        return
    tok_s = None
    if o and (ortak := [i for i in cur if i in o["uretilen"]]):
        tok_s = round(sum(cur[i] - o["uretilen"][i] for i in ortak) / (simdi - o["t"]), 1)
    _hiz[m["port"]] = {"t": simdi, "uretilen": cur, "tok_s": tok_s}
    m["tok_s"] = tok_s


def kimlikler(m: dict) -> list[str]:
    """Kaydin kimligi + takma adlari (Splash deposu / bench ozet.json farkli adla tutabilir; or. yerel GGUF yolu)."""
    return [k for k in [m.get("kimlik"), *(m.get("kimlik_takma") or [])] if k]


def depo_kaydi(depo: dict, m: dict) -> dict | None:
    return next((depo[k] for k in kimlikler(m) if k in depo), None)


def _surum(v) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", str(v or "")))


def hattaki_etiket(kayit: list[dict]) -> str | None:
    """HATTAKI rozeti tek satirda: hat modeli kimligine sahip, zor testi olan kayitlardan en guncel Splash surumlu olan."""
    aday = [m for m in kayit if HAT_MODEL in kimlikler(m) and any(ZOR_SONUC.glob(f'{m["etiket"]}/*/*/sonuc.json'))]
    return max(aday, key=lambda m: _surum(m.get("motor")))["etiket"] if aday else None


def model_satirlari(kayit: list[dict], etkin_e: str | None) -> list[dict]:
    depo = splash_depo()
    enerji = enerji_tum()
    zh = len(gorev_listesi(K / "zor" / "gorevler")) * ORNEK_SAYISI
    gh = len(gorev_listesi(K / "gorsel" / "gorevler")) * ORNEK_SAYISI
    hattaki = hattaki_etiket(kayit)
    r = []
    for m in kayit:
        e = m["etiket"]
        kurulu = bool((d := depo_kaydi(depo, m)) and d["hedef"]) if m.get("kimlik") else None
        r.append({"etiket": e, "ad": m.get("ad") or e, "kimlik": m.get("kimlik"), "motor": m.get("motor"),
                  "karne": bool(m.get("karne")), "kaynak": m.get("kaynak"), "kurulu": kurulu,
                  "hattaki": e == hattaki, "etkin": e == etkin_e,
                  "bench": bench_ozet(m), "zor": zor_efor_ozet(e), "zor_hedef": zh, "zor_efor": m.get("zor_efor") or list(EFORLAR),
                  "gorsel": gorsel_efor_ozet(e), "gorsel_hedef": gh * len(EFORLAR), "hat": hat_ozet(m),
                  "enerji": [{"kaynak": x["kaynak"], "tok_kj": x["tok_kj"], "ort_w": x["ort_w"], "kismi": x["kismi"],
                              "arsiv": x["kaynak"] not in {y["kaynak"] for y in enerji.get(e) or []}}
                             for x in kalici_guc(e, enerji.get(e))[0] or []]})
    return r


def detay(e: str) -> dict | None:
    """Satir acilinca: zor gorev x deneme matrisi, gorsel puanlari, hat isleri is bazinda, bench ayrintisi."""
    m = kayit_bul(e)
    if not m:
        return None
    zg = sorted(set(gorev_listesi(K / "zor" / "gorevler")) | {d.name for d in (ZOR_SONUC / e).iterdir() if d.is_dir()}
                if (ZOR_SONUC / e).exists() else gorev_listesi(K / "zor" / "gorevler"))
    zor = []
    for g in zg:
        hucre = {}
        for f in (ZOR_SONUC / e / g).glob("*/sonuc.json"):
            x = oku_json_onb(f) or {}
            hucre[f.parent.name] = {"gecen": x.get("gecen"), "toplam": x.get("toplam"), "tam": bool(x.get("tam_gecti")),
                                    "sure": x.get("sure_sn"), "tok": x.get("tamamlama_token"), "bitis": x.get("bitis"),
                                    "zaman_asimi": x.get("zaman_asimi")}
        zor.append({"gorev": g, "hucre": hucre})
    gorsel = []
    for g in gorev_listesi(K / "gorsel" / "gorevler"):
        hucre = {}
        for f in (GORSEL_SONUC / e / g).glob("*/sonuc.json"):
            x = oku_json_onb(f) or {}
            hucre[f.parent.name] = {"puan": x.get("puan"), "hata": x.get("hata") if "puan" not in x else None,
                                    "sure": x.get("sure_sn"), "tok": x.get("tamamlama_token")}
        gorsel.append({"gorev": g, "hucre": hucre})
    h, klasor = _hat_ozet(m)
    hat = [{"bolum": k, "is": i.get("is"), "durum": i.get("durum"), "tur": i.get("tur"), "sure": i.get("sure_sn"),
            "kontroller": i.get("kontroller") or {}} for k in ("S4", "S5") for i in (h or {}).get(k) or []]
    return {"etiket": e, "ad": m.get("ad") or e, "kimlik": m.get("kimlik"), "eforlar": m.get("zor_efor") or list(EFORLAR),
            "gorsel_eforlar": list(EFORLAR), "ornek": ORNEK_SAYISI, "zor": zor, "gorsel": gorsel, "hat": hat, "hat_klasor": klasor,
            "bench": bench_ozet(m), "kalici": oku_json(KALICI / f"{e}.json")}


# ---------- Teknik karne: olcumler ----------
def komut(*arg: str) -> str:
    try:
        return subprocess.run(list(arg), capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:
        return ""


def donanim_olc() -> dict:
    """Calisma aninda bir kez olculur (sysctl, system_profiler, df, sw_vers, splash)."""
    s = lambda k: komut("sysctl", "-n", k)
    prof = komut("system_profiler", "SPHardwareDataType", "SPDisplaysDataType")
    alan = lambda ad: (m.group(1).strip() if (m := re.search(rf"^\s*{ad}:\s*(.+)$", prof, re.M)) else None)
    cekirdek = [(s(f"hw.perflevel{i}.physicalcpu"), s(f"hw.perflevel{i}.name")) for i in range(2)]
    try:
        bellek_gb = round(int(s("hw.memsize")) / 2**30)
    except ValueError:
        bellek_gb = None
    disk = komut("df", "-k", str(Path.home())).splitlines()
    try:
        _, top, kul, bos, dolu, *_ = disk[-1].split()
        disk_d = {"bos_gb": round(int(bos) * 1024 / 1e9), "top_gb": round(int(top) * 1024 / 1e9), "dolu": dolu}
    except Exception:
        disk_d = None
    gpu = re.search(r"Chipset Model:\s*(.+)\n(?:.*\n)*?\s*Total Number of Cores:\s*(\d+)(?:.*\n)*?\s*Metal Support:\s*(.+)", prof)
    return {
        "sunucu": {"deger": alan("Model Name"), "alt": s("hw.model")},
        "cpu": {"deger": f'{s("hw.ncpu")} çekirdek' if s("hw.ncpu") else None,
                "alt": " · ".join([s("machdep.cpu.brand_string")] + [f"{n} {ad}" for n, ad in cekirdek if n])},
        "bellek": {"deger": f"{bellek_gb} GB" if bellek_gb else None, "alt": "birleşik bellek (CPU + GPU ortak)"},
        "gpu": {"deger": f"{gpu.group(2)} çekirdek" if gpu else None,
                "alt": f"{gpu.group(1).strip()} · {gpu.group(3).strip()}" if gpu else ""},
        "depolama": {"deger": f'{disk_d["bos_gb"]} GB boş' if disk_d else None,
                     "alt": f'toplam {disk_d["top_gb"]} GB · %{disk_d["dolu"].rstrip("%")} dolu (veri birimi)' if disk_d else ""},
        "yazilim": {"deger": komut("splash", "--version") or None,
                    "alt": f'macOS {komut("sw_vers", "-productVersion")} ({komut("sw_vers", "-buildVersion")})'},
        "guc": {"deger": None, "alt": "macOS powermetrics sudo ister"},
    }


_GGUF_BOY = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
_GGUF_BICIM = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<?", 10: "<Q", 11: "<q", 12: "<d"}


def gguf_baslik(p: Path) -> tuple[dict, list]:
    """Yalniz GGUF basligini okur (anahtar/deger + tensor adlari/boyutlari); agirliklara dokunmaz."""
    with open(p, "rb") as f:
        u32 = lambda: struct.unpack("<I", f.read(4))[0]
        u64 = lambda: struct.unpack("<Q", f.read(8))[0]
        yazi = lambda: f.read(u64()).decode("utf-8", "replace")

        def deger(t: int):
            if t == 8:
                return yazi()
            if t == 9:
                at, n = u32(), u64()
                if at in _GGUF_BOY:
                    f.seek(_GGUF_BOY[at] * n, 1)
                else:
                    for _ in range(n):
                        deger(at)
                return None
            return struct.unpack(_GGUF_BICIM[t], f.read(_GGUF_BOY[t]))[0]

        if f.read(4) != b"GGUF":
            raise ValueError("GGUF degil")
        u32()
        nt, nk = u64(), u64()
        kv = {}
        for _ in range(nk):
            k = yazi()
            kv[k] = deger(u32())
        ts = []
        for _ in range(nt):
            ad = yazi()
            boyut = [u64() for _ in range(u32())]
            u32(); u64()
            ts.append((ad, math.prod(boyut)))
    return kv, ts


def _hub_yolu(p: Path) -> Path:
    """model.json varsayilan HF onbellegini gosterir; QWEN_HUB verildiyse yol oraya tasinir."""
    try:
        return HUB / p.relative_to(HUB_VARSAYILAN) if HUB != HUB_VARSAYILAN else p
    except ValueError:
        return p


def splash_depo() -> dict:
    """Splash deposundaki kurulu modeller: kimlik -> {aile, hedef dosyalar}."""
    r = {}
    for mj in SPLASH_MODELLER.glob(".resolved/*/model.json"):
        d = oku_json(mj) or {}
        hedef = [_hub_yolu(Path(v["path"])) for k, v in (d.get("files") or {}).items() if k.startswith("target/")]
        if d.get("model"):
            r[d["model"]] = {"aile": d.get("family"), "hedef": [p for p in hedef if p.exists()]}
    return r


def param_olc(dosyalar: list[Path]) -> dict | None:
    """GGUF tensor boyutlarindan parametre sayimi. Aktif = uzman disi katmanlar + uzmanlar*(kullanilan/toplam),
    gomme tablolari (token_embd, per_layer_token_embd) haric."""
    kv, ts = {}, []
    try:
        for p in dosyalar:
            k, t = gguf_baslik(p)
            kv.update(k); ts += t
    except Exception:
        return None
    mimari = kv.get("general.architecture")
    kullanilan, toplam_uzman = kv.get(f"{mimari}.expert_used_count"), kv.get(f"{mimari}.expert_count")
    ple = sum(n for a, n in ts if a.startswith("per_layer_token_embd"))
    gomme = sum(n for a, n in ts if a.startswith("token_embd")) + ple
    uzman = sum(n for a, n in ts if "_exps" in a)
    hepsi = sum(n for _, n in ts)
    aktif = (hepsi - gomme - uzman) + (uzman * kullanilan / toplam_uzman if kullanilan and toplam_uzman else 0)
    return {"toplam_b": round((hepsi - ple) / 1e9, 1), "ple_b": round(ple / 1e9, 1), "aktif_b": round(aktif / 1e9, 1),
            "uzman": f"{kullanilan}/{toplam_uzman}" if kullanilan else None,
            "dogal_baglam": kv.get(f"{mimari}.context_length")}


def serve_log_olc(p: Path) -> dict:
    """Splash serve logundan: sunulan baglam, model sinirli pencere, uzman RAM, PLE tablosu."""
    try:
        metin = p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return {}
    r = {}
    if m := re.search(r"Ready · \S+ · context (\S+)", metin):
        r["sunulan"] = m.group(1)
    if m := re.search(r"context \(bound: model; window (\d+)", metin):
        r["dogal"] = int(m.group(1))
    if m := re.search(r"Routed experts load with their layers: memory holds their (\d+) MiB", metin):
        r["uzman_mib"], r["uzman_kip"] = int(m.group(1)), "tamamı RAM'de"
    elif m := re.search(r"Routed experts stream from their files: \d+ slots for \d+ experts \((\d+)%\) in (\d+) MiB", metin):
        r["uzman_mib"], r["uzman_kip"] = int(m.group(2)), f"SSD'den akış · RAM'deki yuva oranı %{m.group(1)}"
    if m := re.search(r"Table \S+ streams from its file: (\d+) MiB stay on the SSD", metin):
        r["ple_ssd_mib"] = int(m.group(1))
    return r


def prefill_olc(p: Path) -> dict | None:
    """Motorun kendi 'own prefill' suresi; yalniz onbelleksiz >= esik token, baska is yokken (decode/other/claim = 0)."""
    try:
        satirlar = p.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return None
    basla = {}
    for s in satirlar:
        if m := re.search(r"Started · request (\d+) · input ([\d,]+) · cached ([\d,]+)", s):
            basla[m.group(1)] = int(m.group(2).replace(",", "")) - int(m.group(3).replace(",", ""))
        elif m := re.search(r"TTFT of request (\d+): [\d.]+ ms: own prefill ([\d.]+), claim wait ([\d.]+), "
                            r"decode ([\d.]+), other prefill ([\d.]+)", s):
            yeni = basla.pop(m.group(1), 0)
            own, *diger = (float(x) for x in m.groups()[1:])
            if yeni >= PREFILL_ESIK_TOKEN and own > 0 and not any(diger):
                return {"tok_s": round(yeni / own * 1000), "token": yeni, "kaynak": p.name}  # ilk uygun istek (bench'te S2)
    return None


_KARNE_SABIT: dict = {}
_karne_imza = {"v": None}
_karne_kilit = threading.Lock()


def karne_sabit() -> dict:
    """Degismeyen kisim (donanim, GGUF, loglar). Donanim acilista bir kez; model meta kayit defterinin karne
    satirlari degisince yeniden olculur. Olculen dolu degerler K/kalici'ya yazilir, bos olanlar oradan gelir."""
    kayit = [m for m in kayit_oku() if m.get("karne")]
    imza = json.dumps(kayit, sort_keys=True, ensure_ascii=False)
    with _karne_kilit:
        if _KARNE_SABIT and _karne_imza["v"] == imza:
            return _KARNE_SABIT
        depo = splash_depo()
        aile_param = {}
        for kimlik, d in depo.items():
            if d["aile"] and d["hedef"] and d["aile"] not in aile_param and (pp := param_olc(d["hedef"])):
                aile_param[d["aile"]] = {**pp, "kaynak": kimlik}
        ayar = oku_json(K / "zor" / "kosu_ayarlari.json") or {}
        gorev = len(gorev_listesi(K / "zor" / "gorevler"))
        modeller = []
        for m in kayit:
            e, kimlik = m["etiket"], m.get("kimlik") or m["etiket"]
            bench, slog, plog = _bench_ad(m), _var_log(m, "zor_serve_log"), _var_log(m, "prefill_log")
            kurulu = depo_kaydi(depo, m)
            own = param_olc(kurulu["hedef"]) if kurulu and kurulu["hedef"] else None  # dosya duruyorsa kendi GGUF'u
            pp = {**own, "kaynak": kimlik} if own else aile_param.get(m.get("aile") or (kurulu or {}).get("aile"))
            b = (oku_json(K / "sonuc" / bench / "ozet.json") or {}) if bench else {}
            s1 = b.get("S1") if b.get("model") in kimlikler(m) else None
            modeller.append(kalici_birlestir(e, {
                "etiket": e, "ad": m.get("ad") or e, "kimlik": kimlik, "motor": f'Splash {m.get("motor") or "?"}',
                "kuant": kimlik.rsplit(":", 1)[-1] if ":" in kimlik else kimlik.rsplit("-", 1)[-1],
                "bicim": "MLX" if kimlik.startswith("mlx-community/") else "GGUF",
                "param": ({**pp, "devralindi": pp["kaynak"] != kimlik} if pp else None),
                "disk_gb": round(sum(p.stat().st_size for p in kurulu["hedef"]) / 1e9, 1) if kurulu and kurulu["hedef"] else None,
                "log": serve_log_olc(K / slog) if slog else {},
                "uretim": ({"tek": s1.get("tek_tok_s"), "dort": s1.get("dort_toplam_tok_s"), "kaynak": f"sonuc/{bench}/ozet.json"}
                           if s1 and "hata" not in s1 else None),
                "prefill": prefill_olc(K / plog) if plog else None,
            }))
        _KARNE_SABIT.update(donanim=_KARNE_SABIT.get("donanim") or donanim_olc(), modeller=modeller,
                            zor_hedef=gorev * (ayar.get("istek", {}).get("n_ornek") or 0),
                            zor_paralel=ayar.get("istek", {}).get("paralel"), zor_gorev=gorev,
                            prefill_esik=PREFILL_ESIK_TOKEN, yenile_sn=KARNE_YENILE_SN)
        _karne_imza["v"] = imza
        return _KARNE_SABIT


GUC_DOSYA = K / os.environ.get("QWEN_GUC_DOSYA", "guc/powermetrics.txt")
GUC_PENCERE = int(os.environ.get("QWEN_GUC_PENCERE_ORNEK", "12"))  # son N ornek (5 sn) ortalamasi


def guc_olc() -> dict:
    """Donanim karti: anlik ve son GUC_PENCERE ornek ortalamasi (CPU+GPU+ANE). Artimli okuyucuyu kullanir (dosyanin tamamini okumaz)."""
    if not GUC_DOSYA.exists():
        return {"deger": None, "alt": "ölçülmedi (powermetrics çalışmıyor)"}
    ornek = guc_ornekler()
    if not ornek:
        return {"deger": None, "alt": "ölçülmedi (örnek yok)"}
    son = ornek[-GUC_PENCERE:]
    sure = sum(o[1] for o in son)
    canli = subprocess.run(["pgrep", "-x", "powermetrics"], capture_output=True).returncode == 0
    return {"deger": f"{ornek[-1][5] / 1000:.1f} W",
            "alt": f"son {sure / 60:.0f} dk ort {sum(o[5] for o in son) / len(son) / 1000:.1f} W · tepe {max(o[5] for o in son) / 1000:.1f} W · "
                   f"GPU {ornek[-1][3] / 1000:.1f} W · CPU+GPU+ANE (yonga), powermetrics {'canlı' if canli else 'DURDU'}"}


# ---------- Guc zaman serisi + model basina enerji ----------
GUC_ILK_OKUMA_BAYT = int(os.environ.get("QWEN_GUC_ILK_OKUMA_BAYT", str(256 * 2**20)))  # acilista sondan en fazla bu kadar
GUC_GRAFIK_DK = int(os.environ.get("QWEN_GUC_GRAFIK_DK", "30"))
GUC_GRAFIK_AZAMI_DK = int(os.environ.get("QWEN_GUC_GRAFIK_AZAMI_DK", "720"))
GUC_KAPSAMA_MIN = float(os.environ.get("QWEN_GUC_KAPSAMA_MIN", "0.8"))  # pencerenin bu kadari orneklenmis olmali
GUC_HIZ_MAX_ISTEM = int(os.environ.get("QWEN_GUC_HIZ_MAX_ISTEM", "200"))  # hiz testi: kisa istemli (S1) istekler
# hiz testi pencereleri: etiket -> bench sirasindaki serve logu (K'ya gore). Dosya yoksa atlanir.
GUC_BENCH_LOG = {"swift_iq3s": "swift_bench_serve.log"}

_guc = {"poz": 0, "boyut": 0, "ornek": [], "artik": ""}
_guc_kilit = threading.Lock()
_BASLIK = re.compile(r"\*\*\* Sampled system activity \((.+?)\) \(([\d.]+)ms elapsed\) \*\*\*")


def _guc_blok_coz(blok: str):
    m = _BASLIK.search(blok)
    if not m:
        return None
    try:
        t = __import__("datetime").datetime.strptime(m.group(1), "%a %b %d %H:%M:%S %Y %z").timestamp()
    except ValueError:
        return None
    v = {}
    for ad, desen in (("cpu", r"CPU Power: (\d+) mW"), ("gpu", r"GPU Power: (\d+) mW"),
                      ("ane", r"ANE Power: (\d+) mW"), ("top", r"Combined Power \(CPU \+ GPU \+ ANE\): (\d+) mW")):
        if not (x := re.search(desen, blok)):
            return None  # ornek henuz tam yazilmamis
        v[ad] = int(x.group(1))
    return (t, float(m.group(2)) / 1000, v["cpu"], v["gpu"], v["ane"], v["top"])


def guc_ornekler() -> list:
    """powermetrics dosyasini artimli okur: acilista yalniz sondan (seek), sonra yalniz yeni baytlar.
    Ornek: (bitis_epoch, sure_s, cpu_mW, gpu_mW, ane_mW, toplam_mW)."""
    with _guc_kilit:
        try:
            boyut = GUC_DOSYA.stat().st_size
        except OSError:
            return []
        if boyut < _guc["boyut"]:  # dosya bastan yazildi
            _guc.update(poz=0, ornek=[], artik="")
        if not _guc["poz"] and not _guc["ornek"]:
            _guc["poz"] = max(0, boyut - GUC_ILK_OKUMA_BAYT)
        if boyut > _guc["poz"]:
            with open(GUC_DOSYA, "rb") as f:
                f.seek(_guc["poz"])
                yeni = f.read(boyut - _guc["poz"]).decode("utf-8", "replace")
            _guc["poz"] = boyut
            metin = _guc["artik"] + yeni
            parcalar = re.split(r"(?=\*\*\* Sampled system activity)", metin)
            _guc["artik"] = parcalar.pop() if parcalar else ""  # son blok yarim olabilir
            for p in parcalar:
                if o := _guc_blok_coz(p):
                    _guc["ornek"].append(o)
        _guc["boyut"] = boyut
        return list(_guc["ornek"])


def guc_seri(dk: int) -> dict:
    ornek = guc_ornekler()
    sinir = time.time() - dk * 60
    s = [o for o in ornek if o[0] >= sinir]
    ozet = {}
    for i, ad in ((2, "cpu"), (3, "gpu"), (4, "ane"), (5, "top")):
        if s:
            ozet[ad] = {"anlik": s[-1][i] / 1000, "ort": round(sum(o[i] for o in s) / len(s) / 1000, 2),
                        "tepe": max(o[i] for o in s) / 1000}
    return {"dk": dk, "canli": subprocess.run(["pgrep", "-x", "powermetrics"], capture_output=True).returncode == 0,
            "ilk_ornek": ornek[0][0] if ornek else None,
            "aralik_s": round(sum(o[1] for o in s) / len(s), 1) if s else None,
            "seri": [[round(o[0]), o[2], o[3], o[4], o[5]] for o in s], "ozet": ozet}


def _birlesim(araliklar: list) -> list:
    r = []
    for a, b in sorted(araliklar):
        if r and a <= r[-1][1]:
            r[-1][1] = max(r[-1][1], b)
        else:
            r.append([a, b])
    return r


def _zor_gorsel_aralik(kok: Path, etiket: str) -> list:
    """sonuc.json mtime = bitis, sure_sn = istek suresi -> (bas, bit, token)."""
    r = []
    for f in kok.glob(f"{etiket}/*/*/sonuc.json"):
        try:
            x = json.loads(f.read_text())
            bit = f.stat().st_mtime
            if x.get("sure_sn") and x.get("tamamlama_token") is not None:
                r.append((bit - float(x["sure_sn"]), bit, int(x["tamamlama_token"])))
        except Exception:
            continue
    return r


def _bench_aralik(log: Path) -> list:
    """Bench serve logundaki kisa istemli istekler: Started -> Done saatleri (tarih: dosyanin dogum gunu, gece yarisi gecisi izlenir)."""
    try:
        st = log.stat()
        satirlar = log.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    dt = __import__("datetime")
    gun = dt.datetime.fromtimestamp(getattr(st, "st_birthtime", st.st_mtime)).replace(hour=0, minute=0, second=0, microsecond=0)
    onceki, bas, r = None, {}, []
    for s in satirlar:
        if not (m := re.match(r"(\d\d):(\d\d):(\d\d) ", s)):
            continue
        sn = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
        if onceki is not None and sn < onceki:
            gun += dt.timedelta(days=1)
        onceki = sn
        t = gun.timestamp() + sn
        if x := re.search(r"Started · request (\d+) · input ([\d,]+) · cached ([\d,]+)", s):
            bas[x.group(1)] = (t, int(x.group(2).replace(",", "")))
        elif x := re.search(r"Done · request (\d+) · .*?output ([\d,]+)", s):
            if (b := bas.pop(x.group(1), None)) and b[1] <= GUC_HIZ_MAX_ISTEM:
                r.append((b[0], t, int(x.group(2).replace(",", ""))))
    return r


def _kes(araliklar: list, a0: float, b0: float) -> list:
    return [[max(a, a0), min(b, b0)] for a, b in araliklar if min(b, b0) > max(a, a0)]


def _cikar(araliklar: list, cikan: list) -> list:
    r = []
    for a, b in araliklar:
        parca = [[a, b]]
        for c, d in cikan:
            parca = [x for p in parca for x in ([[p[0], min(p[1], c)]] if p[0] < c else []) + ([[max(p[0], d), p[1]]] if p[1] > d else [])]
        r += [x for x in parca if x[1] > x[0]]
    return r


def _ortusme(a: float, b: float, pencere: list) -> float:
    return sum(max(0.0, min(b, d) - max(a, c)) for c, d in pencere)


# Faz loglari: (kaynak, log yolu K'ya gore, log adi -> etiket eslemesi; eslemede yoksa ad = etiket)
FAZ_LOGLARI = [
    ("zor", "zor/zor_hepsi.log", {}),
    ("zor", "zor/zor_qwen4_rco.log", {}),
    ("zor", "zor/zor_flash_180.log", {}),
    ("gorsel", "gorsel/gorsel_zincir.log", {"flash": "flash_iq3xxs_180", "swift": "swift_iq3s"}),
    # 15 Ara: zincir_yeni.sh satiri "<etiket> <faz> basladi|bitti" (faz: bench/zor/gorsel)
    ("zor", "zincir_yeni.log", {}, "zor"),
    ("gorsel", "zincir_yeni.log", {}, "gorsel"),
]
_FAZ = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (\S+) (basladi|bitti)\b")
_FAZ_ADLI = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (\S+) (\S+) (basladi|bitti)\b")


def faz_pencereleri() -> dict:
    """(kaynak, etiket) -> [bas, bit] : faz logundaki son 'basladi' ile onu izleyen 'bitti'. Bitmemis faz alinmaz."""
    dt = __import__("datetime").datetime
    r = {}
    for kaynak, yol, esle, *faz in FAZ_LOGLARI:
        try:
            satirlar = (K / yol).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        acik = {}
        for s in satirlar:
            if faz:
                if not (m2 := _FAZ_ADLI.match(s)) or m2.group(3) != faz[0]:
                    continue
                ts, ad, olay = m2.group(1), m2.group(2), m2.group(4)
            elif m := _FAZ.match(s):
                ts, ad, olay = m.group(1), m.group(2), m.group(3)
            else:
                continue
            t = dt.strptime(ts, "%Y-%m-%d %H:%M:%S").timestamp()
            e = esle.get(ad, ad)
            if olay == "basladi":
                acik[e] = t
            elif e in acik:
                r[(kaynak, e)] = [acik.pop(e), t]
    return r


def _serve_log_pencere(log: Path):
    """Faz logu yoksa yedek: serve logundaki ilk Started -> son Done."""
    try:
        st = log.stat()
        satirlar = log.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    dt = __import__("datetime")
    gun = dt.datetime.fromtimestamp(getattr(st, "st_birthtime", st.st_mtime)).replace(hour=0, minute=0, second=0, microsecond=0)
    onceki, ilk, son = None, None, None
    for s in satirlar:
        if not (m := re.match(r"(\d\d):(\d\d):(\d\d) (Started|Done) · request", s)):
            continue
        sn = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
        if onceki is not None and sn < onceki:
            gun += dt.timedelta(days=1)
        onceki = sn
        t = gun.timestamp() + sn
        if m.group(4) == "Started" and ilk is None:
            ilk = t
        elif m.group(4) == "Done":
            son = t
    return [ilk, son] if ilk and son and son > ilk else None


def _token_toplam(kok: Path, etiket: str) -> tuple[int, int]:
    t, n = 0, 0
    for f in kok.glob(f"{etiket}/*/*/sonuc.json"):
        try:
            x = json.loads(f.read_text())
        except Exception:
            continue
        if x.get("tamamlama_token") is not None:
            t += int(x["tamamlama_token"]); n += 1
    return t, n


def guc_model_enerji(modeller: list, paralel, serve_loglari: dict) -> dict:
    """Model basina enerji.
    - hiz testi: serve logundaki kisa istemli isteklerin Started->Done araliklari (istek bazli, oransal token).
    - zor / gorsel: pencere FAZ LOGUNDAN (yoksa serve logu Started->Done); token = etiketin tum sonuc.json
      tamamlama_token toplami. Guc ornegi pencerenin yalniz bir kismini kapsiyorsa token o oranla olceklenir ('kısmi')."""
    ornek = guc_ornekler()
    if not ornek:
        return {}
    ilk, son = ornek[0][0] - ornek[0][1], ornek[-1][0]
    fazlar = faz_pencereleri()
    r = {}
    for e, kimlik in modeller:
        sonuc = []
        # --- hiz testi (istek bazli; degismedi)
        if (lg := GUC_BENCH_LOG.get(e)) and (ar := _bench_aralik(K / lg)):
            pencere = _kes(_birlesim([(a, b) for a, b, _ in ar]), ilk, son)
            sure = sum(b - a for a, b in pencere)
            orn = [o for o in ornek if any(a <= o[0] - o[1] / 2 <= b for a, b in pencere)]
            if sure > 0 and orn:
                token = sum(t * _ortusme(a, b, pencere) / (b - a) for a, b, t in ar if b > a)
                ort_w = sum(o[5] for o in orn) / len(orn) / 1000
                kapsama = sum(o[1] for o in orn) / sure
                sonuc.append({"kaynak": "hız testi", "ort_w": round(ort_w, 1), "tok_kj": round(token / (ort_w * sure / 1000), 1),
                              "sure_dk": round(sure / 60, 1), "ornek": len(orn), "token": round(token),
                              "istek": sum(1 for a, b, _ in ar if _ortusme(a, b, pencere) > 0),
                              "kapsama": round(min(kapsama, 1), 2), "kismi": False, "pencere_kaynak": "serve logu"})
        # --- zor / gorsel (faz penceresi)
        for kaynak, kok, ad in (("zor", K / "zor" / "sonuc", f"zor test, {paralel} paralel" if paralel else "zor test"),
                                ("gorsel", GORSEL_SONUC, "görsel test")):
            token, n = _token_toplam(kok, e)
            if not n:
                continue
            pk = "faz logu"
            if not (w := fazlar.get((kaynak, e))):
                w = _serve_log_pencere(K / serve_loglari[e]) if kaynak == "zor" and serve_loglari.get(e) else None
                pk = "serve logu"
            if not w:
                continue
            a0, b0 = w
            orn = [o for o in ornek if a0 <= o[0] - o[1] / 2 <= b0]
            if not orn:
                continue
            kapali = min(b0, son) - max(a0, ilk)  # guc olcumunun kapsadigi kisim
            if kapali <= 0:
                continue
            oran = kapali / (b0 - a0)
            ort_w = sum(o[5] for o in orn) / len(orn) / 1000
            tok = token * oran
            sonuc.append({"kaynak": ad, "ort_w": round(ort_w, 1), "tok_kj": round(tok / (ort_w * kapali / 1000), 1),
                          "sure_dk": round(kapali / 60, 1), "ornek": len(orn), "token": round(tok), "istek": n,
                          "kapsama": round(min(sum(o[1] for o in orn) / kapali, 1), 2), "kismi": oran < 1,
                          "oran": round(oran, 2), "pencere_kaynak": pk,
                          "pencere": [time.strftime("%d.%m %H:%M:%S", time.localtime(max(a0, ilk))),
                                      time.strftime("%H:%M:%S", time.localtime(min(b0, son)))]})
        if sonuc:
            r[e] = sonuc
    return r


def gorsel_karne(etiket: str) -> dict | None:
    """gorsel/sonuc/<etiket>/*/*/sonuc.json -> tur (svg/html) x efor (none/high): n, ortalama puan, ortalama dk."""
    r = {}
    for f in GORSEL_SONUC.glob(f"{etiket}/*/*/sonuc.json"):
        try:
            x = json.loads(f.read_text())
            efor = f.parent.name.split("_")[0]
            r.setdefault(x["tur"], {}).setdefault(efor, []).append((float(x["puan"]), float(x["sure_sn"])))
        except Exception:
            continue
    if not r:
        return None
    return {tur: {ef: {"n": len(v), "puan": round(sum(p for p, _ in v) / len(v), 3),
                       "dk": round(sum(t for _, t in v) / len(v) / 60, 1)} for ef, v in d.items()} for tur, d in r.items()}


def karne() -> dict:
    sabit = karne_sabit()
    hedef = sabit["zor_hedef"]
    surum = (sabit["donanim"]["yazilim"]["deger"] or "").split()[-1:]
    modeller = []
    for m in sabit["modeller"]:
        z = zor_efor_ozet(m["etiket"])
        modeller.append({**m, "zor": {"none": z.get("none"), "high": z.get("high")}, "rozetler": [],
                         "hattaki": m["kimlik"] == HAT_MODEL and m["motor"].split()[-1:] == surum})
    for m in modeller:
        if m["hattaki"]:
            m["rozetler"].append("HATTAKİ")
    hizli = [m for m in modeller if m["uretim"] and m["uretim"]["tek"]]
    if hizli:
        max(hizli, key=lambda m: m["uretim"]["tek"])["rozetler"].append("EN HIZLI")
    tam = [m for m in modeller if (h := m["zor"]["high"]) and h["n"] == hedef]
    if tam:
        max(tam, key=lambda m: (m["zor"]["high"]["tam"], m["zor"]["high"]["test"]))["rozetler"].append("EN İSABETLİ")
    enerji = enerji_tum()
    for m in modeller:
        m["guc"], arsivden = kalici_guc(m["etiket"], enerji.get(m["etiket"]))
        if arsivden:
            m["arsiv"] = m["arsiv"] + ["guc"]
        m["gorsel"] = gorsel_karne(m["etiket"])
    don = {**sabit["donanim"], "guc": guc_olc()}
    return {**sabit, "donanim": don, "modeller": modeller, "guc_kapsama_min": GUC_KAPSAMA_MIN,
            "guc_ilk_ornek": (o[0][0] if (o := guc_ornekler()) else None)}


def durum() -> dict:
    kesif()
    kayit = kayit_oku()
    try:
        bos = int(subprocess.run(["sysctl", "-n", "kern.memorystatus_level"], capture_output=True, text=True).stdout)
    except Exception:
        bos = None
    motorlar = [motor(8000), motor(8001)]
    for m in motorlar:
        hiz_ekle(m)
    simdi = simdi_durumu(kayit)
    f = simdi.get("faz") or {}
    return {
        "zaman": time.strftime("%H:%M:%S"),
        "yenile_sn": PANEL_YENILE_SN,
        "motorlar": motorlar,
        "bellek_bos_yuzde": bos,
        "guc": guc_olc(),
        "simdi": simdi,
        "olaylar": zaman_cizelgesi(kayit),
        "modeller": model_satirlari(kayit, f.get("etiket") if f.get("canli") else None),
        "kayit": {"dosya": str(KAYIT), "sayi": len(kayit), "hata": _kayit["hata"]},
    }


SAYFA = r"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><title>Qwen kıyası — canlı</title>
<style>
:root{--lac:#1E2A38;--teal:#176E7E;--cyan:#43C2D6;--kir:#C0392B;--bg:#ECEEF0;--t2:#4A5A66;--t3:#8A96A0;--br:#E2E5E8}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 -apple-system,system-ui,sans-serif;background:var(--bg);color:var(--lac)}
header{background:var(--lac);color:#fff;padding:12px 20px;display:flex;justify-content:space-between;align-items:center;border-bottom:3px solid var(--kir)}
header b{color:var(--cyan)}main{padding:16px 20px;display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(420px,1fr))}
.kart{background:#fff;border:1px solid var(--br);border-radius:8px;padding:14px}.genis{grid-column:1/-1}
h2{margin:0 0 10px;font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:var(--t2)}
.rozet{display:inline-block;padding:2px 8px;border-radius:10px;font-size:12px;font-weight:600}
.hazır{background:#DFF3EE;color:var(--teal)}.kapalı{background:#F4F5F6;color:var(--t3)}.açılıyor,.yükleniyor{background:#FFF4D6;color:#8A6500}
.bar{height:10px;background:var(--br);border-radius:5px;overflow:hidden;margin:4px 0 10px}.bar i{display:block;height:100%;background:var(--teal)}
pre{margin:0;font:12px/1.5 ui-monospace,Menlo,monospace;white-space:pre-wrap;color:var(--t2)}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--br)}
th{color:var(--t2);font-weight:600}td.bos{color:var(--t3)}.hata{color:var(--kir);font-weight:600}
.satir{display:flex;justify-content:space-between;gap:10px;margin-bottom:6px}.k{color:var(--t3)}

#karne{--k0:#121A23;--k1:#1E2A38;--k2:#243344;--kc:#2E3F52;--kt:#E6EBEF;--kt2:#A9B4BE;--kt3:#7D8B97;--kv:#43C2D6;--kh:#F2A65A;
 background:var(--k0);color:var(--kt);padding:18px 20px 20px}
#karne h2{color:var(--kt2);margin:0 0 12px}#karne .baslik{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
#karne .baslik small{color:var(--kt3);font-size:12px}
.dk-izgara{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));margin-bottom:18px}
.dk{background:var(--k1);border:1px solid var(--kc);border-top:2px solid var(--kv);border-radius:8px;padding:10px 12px}
.dk h3{margin:0 0 6px;font-size:11px;letter-spacing:.08em;color:var(--kt3);font-weight:700}
.dk .d{font-size:20px;font-weight:700;color:#fff}.dk .d.yok{font-size:14px;color:var(--kt3);font-weight:600}
.dk .a{font-size:12px;color:var(--kt3);margin-top:2px}
.mt-sar{overflow-x:auto;border:1px solid var(--kc);border-radius:8px;background:var(--k1)}
#karne table{font-size:13px;min-width:1180px}#karne th,#karne td{border-bottom:1px solid var(--kc);padding:8px 10px;vertical-align:top;color:var(--kt)}
#karne th{color:var(--kt2);font-size:11px;text-transform:uppercase;letter-spacing:.04em;background:var(--k2);position:sticky;top:0}
#karne tr:last-child td{border-bottom:0}#karne tr.hat td{background:rgba(67,194,214,.07)}
#karne td .alt{display:block;color:var(--kt3);font-size:11px;margin-top:2px}#karne td.yok{color:var(--kt3);font-style:italic}
#karne th.hiz{color:var(--kh)}#karne td.hiz{color:var(--kh);font-weight:700;font-variant-numeric:tabular-nums}
#karne td.hiz.yok{font-weight:400}#karne td.sayi{font-variant-numeric:tabular-nums}
.mr{display:inline-block;margin-left:6px;padding:1px 6px;border-radius:4px;font-size:10px;font-weight:700;letter-spacing:.04em;vertical-align:1px}
.mr[data-r="HATTAKİ"]{background:#176E7E;color:#fff}.mr[data-r="EN HIZLI"]{background:rgba(242,166,90,.18);color:var(--kh);border:1px solid rgba(242,166,90,.5)}
.mr[data-r="EN İSABETLİ"]{background:rgba(67,194,214,.15);color:var(--kv);border:1px solid rgba(67,194,214,.5)}
.dipnot{display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));margin-top:12px}
.dipnot div{background:var(--k1);border:1px solid var(--kc);border-left:3px solid var(--kv);border-radius:6px;padding:8px 10px;font-size:12px;color:var(--kt2)}
.dipnot div.h{border-left-color:var(--kh)}.dipnot b{color:var(--kt)}
.guc-kutu{background:var(--k1);border:1px solid var(--kc);border-radius:8px;padding:10px 12px;margin-bottom:18px}
.guc-ust{display:flex;justify-content:space-between;gap:12px;font-size:12px;color:var(--kt2);margin-bottom:6px;flex-wrap:wrap}.guc-ust b{color:var(--kt)}
#guc-svg{width:100%;height:220px;display:block}#guc-svg text{fill:var(--kt3);font-size:11px}
.guc-etiket{display:flex;gap:18px;flex-wrap:wrap;font-size:12px;color:var(--kt2);margin-top:6px}.guc-etiket i{display:inline-block;width:10px;height:3px;margin-right:6px;vertical-align:middle}
.guc-etiket b{color:var(--kt);font-variant-numeric:tabular-nums}
.arsiv{display:inline-block;margin-left:5px;padding:0 5px;border-radius:3px;font-size:10px;font-weight:700;letter-spacing:.03em;color:#F2A65A;border:1px dashed rgba(242,166,90,.6);vertical-align:1px;font-style:normal}

/* ---------- Alt bolum: su an + birlesik tablo + zaman cizelgesi (karne gorsel dili) ---------- */
#alt,#simdi-bolum{--k0:#121A23;--k1:#1E2A38;--k2:#243344;--kc:#2E3F52;--kt:#E6EBEF;--kt2:#A9B4BE;--kt3:#7D8B97;--kv:#43C2D6;--kh:#F2A65A;--ok:#4FD1A5;--no:#F07167;--yari:#F2C14E;
 background:var(--k0);color:var(--kt);padding:4px 20px 28px;border-top:1px solid var(--kc)}
#alt h2,#simdi-bolum h2{color:var(--kt2);margin:18px 0 12px}#alt .baslik,#simdi-bolum .baslik{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}
#simdi-bolum{padding-bottom:18px;border-top:0;border-bottom:1px solid var(--kc)}
#alt .baslik small,#simdi-bolum .baslik small{color:var(--kt3);font-size:12px}
.gizli{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.ok{color:var(--ok);font-weight:700}.no{color:var(--no);font-weight:700}.yari{color:var(--yari);font-weight:700}
.simdi-izgara{display:grid;gap:10px;grid-template-columns:2fr 1fr 1fr 1fr}
@media (max-width:1100px){.simdi-izgara{grid-template-columns:1fr 1fr}}
.sk{background:var(--k1);border:1px solid var(--kc);border-top:2px solid var(--kv);border-radius:8px;padding:12px 14px;min-width:0}
.sk h3{margin:0 0 6px;font-size:11px;letter-spacing:.08em;color:var(--kt3);font-weight:700}
.sk .d{font-size:20px;font-weight:700;color:#fff;font-variant-numeric:tabular-nums}.sk .d.kucuk{font-size:15px}
.sk .a{font-size:12px;color:var(--kt3);margin-top:3px}.sk .a b{color:var(--kt2)}
.sk.ana{border-top-color:var(--kh)}.sk.ana.bos{border-top-color:var(--kc)}.sk.ana.yarim{border-top-color:var(--no)}
.durum{display:inline-block;padding:2px 9px;border-radius:10px;font-size:11px;font-weight:800;letter-spacing:.06em;margin-bottom:6px}
.durum.kosuyor{background:rgba(242,166,90,.16);color:var(--kh);border:1px solid rgba(242,166,90,.5)}
.durum.bosta{background:var(--k2);color:var(--kt2);border:1px solid var(--kc)}.durum.yarim{background:rgba(240,113,103,.14);color:var(--no);border:1px solid rgba(240,113,103,.5)}
.ilerleme{height:10px;background:var(--k2);border-radius:5px;overflow:hidden;margin:10px 0 4px;border:1px solid var(--kc)}
.ilerleme i{display:block;height:100%;background:linear-gradient(90deg,#176E7E,var(--kv))}
.plan{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px;padding:0;list-style:none}
.plan li{font-size:12px;padding:3px 8px;border-radius:5px;background:var(--k2);border:1px solid var(--kc);color:var(--kt2)}
.plan li.simdi{border-color:var(--kh);color:var(--kh)}.plan li.hata{border-color:rgba(240,113,103,.6);color:var(--no)}
.mtr{display:inline-block;padding:1px 7px;border-radius:9px;font-size:11px;font-weight:700}
.mtr.hazır{background:rgba(79,209,165,.14);color:var(--ok)}.mtr.kapalı{background:var(--k2);color:var(--kt3)}
.mtr.açılıyor,.mtr.yükleniyor{background:rgba(242,193,78,.14);color:var(--yari)}
.simdi-alt{display:grid;gap:10px;grid-template-columns:1.3fr 1fr;margin-top:10px}
@media (max-width:1100px){.simdi-alt{grid-template-columns:1fr}}
.kutu{background:var(--k1);border:1px solid var(--kc);border-radius:8px;padding:10px 12px;min-width:0}
.kutu h3{margin:0 0 8px;font-size:11px;letter-spacing:.08em;color:var(--kt3);font-weight:700}
.kutu pre{margin:0;font:12px/1.5 ui-monospace,Menlo,monospace;white-space:pre-wrap;word-break:break-all;color:var(--kt2)}
.kutu table{width:100%;font-size:12px;border-collapse:collapse}.kutu th,.kutu td{padding:4px 6px;border-bottom:1px solid var(--kc);text-align:left;color:var(--kt)}
.kutu th{color:var(--kt3);font-weight:600;font-size:11px}.kutu tr:last-child td{border-bottom:0}
.kuyruk{margin:0;padding:0;list-style:none;font-size:12px;color:var(--kt2)}.kuyruk li{padding:3px 0;border-bottom:1px solid var(--kc)}.kuyruk li:last-child{border-bottom:0}
.kuyruk code{color:var(--kt);font:12px ui-monospace,Menlo,monospace}
#birlesik{font-size:13px;min-width:1250px;width:100%;border-collapse:collapse}
#birlesik th,#birlesik td{border-bottom:1px solid var(--kc);padding:8px 10px;vertical-align:top;color:var(--kt);text-align:left}
#birlesik thead th{color:var(--kt2);font-size:11px;text-transform:uppercase;letter-spacing:.04em;background:var(--k2);position:sticky;top:0}
#birlesik thead th.grup{text-align:center;border-left:1px solid var(--kc)}#birlesik .sol{border-left:1px solid var(--kc)}
#birlesik tbody th{font-weight:400}
#birlesik td .alt,#birlesik th .alt{display:block;color:var(--kt3);font-size:11px;margin-top:2px}
#birlesik td.yok{color:var(--kt3)}#birlesik td.sayi,#birlesik td.hiz{font-variant-numeric:tabular-nums}
#birlesik td.hiz{color:var(--kh);font-weight:700}#birlesik td.hiz .alt{font-weight:400}
#birlesik tr.etkin>*{background:rgba(242,166,90,.07)}#birlesik tr.hat>*{background:rgba(67,194,214,.06)}
#birlesik tr.gecmis>* {opacity:.92}
button.ac{all:unset;cursor:pointer;color:var(--kt);border-radius:4px;padding:1px 2px}
button.ac:focus-visible{outline:2px solid var(--kv);outline-offset:2px}button.ac:hover b{text-decoration:underline}
.sil{color:var(--kh)}
tr.detay>td{background:var(--k0)!important;padding:12px 14px 16px}
.detay-izgara{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(560px,1fr))}.detay-izgara .kutu{overflow-x:auto}
.matris td,.matris th{text-align:center!important;white-space:nowrap}.matris td:first-child,.matris th:first-child{text-align:left!important}
.olaylar{list-style:none;margin:0;padding:0;background:var(--k1);border:1px solid var(--kc);border-radius:8px;columns:2 520px;column-gap:0}
.olaylar li{display:flex;gap:10px;padding:6px 12px;border-bottom:1px solid var(--kc);font-size:13px;break-inside:avoid;color:var(--kt2)}
.olaylar time{color:var(--kt3);font-variant-numeric:tabular-nums;white-space:nowrap;font-size:12px;padding-top:1px}
.olaylar li.hata{background:rgba(240,113,103,.09);color:#FFD9D5;border-left:3px solid var(--no)}
.olaylar li.zincir{color:var(--kt);font-weight:600}.olaylar li.basla{color:var(--kt)}
#alt .dipnot div{background:var(--k1)}
</style></head><body>
<header><div><b>Qwen</b> model kıyası — canlı izleme</div><div id="zaman">…</div></header>
<section id="simdi-bolum" aria-labelledby="simdi-baslik">
<div class="baslik"><h2 id="simdi-baslik">Şu an</h2><small id="simdi-zaman">…</small></div>
<p id="simdi-ozet" class="gizli" aria-live="polite"></p>
<div id="simdi"><div class="sk">yükleniyor…</div></div>
</section>
<section id="karne" aria-labelledby="karne-baslik">
<div class="baslik"><h2 id="karne-baslik">Teknik karne</h2><small id="karne-zaman">ölçülüyor…</small></div>
<div class="dk-izgara" id="donanim" role="list"></div>
<div class="guc-kutu"><div class="guc-ust"><b>Yonga gücü — son <span id="guc-dk">…</span> dk</b><span id="guc-motor"></span></div>
<svg id="guc-svg" role="img" aria-label="CPU, GPU, ANE ve toplam güç zaman serisi"></svg>
<div class="guc-etiket" id="guc-etiket"></div></div>
<div class="mt-sar"><table id="karne-tablo" aria-describedby="karne-dipnot"></table></div>
<div class="dipnot" id="karne-dipnot"></div>
</section>
<section id="alt" aria-label="Birleşik sonuçlar ve zaman çizelgesi">
<div class="baslik"><h2 id="tablo-baslik">Tüm modeller — birleşik sonuçlar</h2><small id="tablo-not"></small></div>
<div class="mt-sar"><table id="birlesik" aria-labelledby="tablo-baslik"></table></div>
<div class="dipnot" id="birlesik-dipnot"></div>
<div class="baslik"><h2 id="olay-baslik">Zaman çizelgesi</h2><small id="olay-not"></small></div>
<ol id="olaylar" class="olaylar" aria-labelledby="olay-baslik" reversed></ol>
</section>
<script>
const e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const tr=(x,d=0)=>x==null?'—':Number(x).toLocaleString('tr',{maximumFractionDigits:d,minimumFractionDigits:d});
const sure=sn=>sn==null?'—':sn<90?Math.round(sn)+' sn':sn<5400?Math.round(sn/60)+' dk':tr(sn/3600,1)+' sa';
const YOK='<td class="yok"><span aria-hidden="true">—</span><span class="gizli">ölçülmedi</span></td>';
const isr=(ok,kismi)=>ok?'<span class="ok" role="img" aria-label="tam">✓</span>':kismi?'<span class="yari" role="img" aria-label="kısmi">◐</span>':'<span class="no" role="img" aria-label="başarısız">✗</span>';
const FAZ_KISA={bench:'hız',zor:'zor',gorsel:'görsel',hat:'hat'};
const ACIK=new Set(new URLSearchParams(location.search).getAll('ac')), DETAY={};  // ?ac=<etiket> satiri acik baslatir
let sonOzet='';
const kimlikId=x=>'d-'+String(x).replace(/[^a-zA-Z0-9_-]/g,'_');

function motorKart(m,baslik){
 if(!m)return '';
 const ur=m.canli.reduce((a,r)=>a+r.uretilen,0);
 return `<div class="sk"><h3>${baslik}</h3><div><span class="mtr ${e(m.durum)}">${e(m.durum)}</span></div>`+
  `<div class="a" title="${e(m.model||'')}">${e(m.model||'model yok')}</div>`+
  (m.durum==='hazır'?`<div class="d" style="margin-top:6px">${m.tok_s!=null?tr(m.tok_s,1):'—'} <span style="font-size:12px;color:var(--kt3);font-weight:600">token/sn</span></div>`+
   `<div class="a">${m.canli.length} etkin istek${m.canli.length?' · '+tr(ur)+' token üretildi':''}${m.bekleyen?' · kuyrukta '+m.bekleyen:''}</div>`+
   (m.bellek_baskisi?`<div class="a">bellek baskısı ${e(m.bellek_baskisi)} · ısı ${e(m.isi)}</div>`:''):'')+'</div>';
}
function simdiCiz(d){
 const s=d.simdi,f=s.faz,m1=d.motorlar.find(m=>m.port===8001),m0=d.motorlar.find(m=>m.port===8000);
 const tur=s.yarim?'yarim':s.etkin?'kosuyor':'bos', et=s.yarim?'YARIM KALDI':s.etkin?'● KOŞUYOR':'BOŞTA';
 let ana=`<div class="sk ana ${tur==='bos'?'bos':tur==='yarim'?'yarim':''}"><span class="durum ${tur==='bos'?'bosta':tur}">${et}</span>`;
 if(s.yarim)ana+=`<div class="a">Zincir logunda <b>BITTI</b> yok ama çalışan zincir süreci de yok — zincir yarıda kesilmiş olabilir.</div>`;
 if(f&&f.canli){
  const p=f.hedef?Math.min(100,f.biten/f.hedef*100):0;
  ana+=`<div class="d">${e(f.ad)}</div><div class="a"><b>${e(f.faz_adi)}</b> · başladı ${e(f.basladi)} · geçen ${sure(f.gecen_sn)}${f.kalan_sn!=null?' · kalan ≈ <b>'+sure(f.kalan_sn)+'</b>':''}</div>`+
   (f.hedef?`<div class="ilerleme" role="progressbar" aria-valuemin="0" aria-valuemax="${f.hedef}" aria-valuenow="${f.biten}" aria-label="${e(f.faz_adi)} ilerlemesi"><i style="width:${p}%"></i></div><div class="a"><b>${f.biten} / ${f.hedef}</b> (%${Math.round(p)})${f.yeni!==f.biten?' · bu koşuda '+f.yeni:''}</div>`:'');
 }else if(s.etkin){
  ana+=`<div class="d kucuk">Hazırlık / geçiş</div><div class="a">${e(s.son_olay?s.son_olay.metin:'')} · ${e(s.son_olay?s.son_olay.saat.slice(11,16):'')}</div>`;
 }else{
  ana+=`<div class="d kucuk">Şu an koşan test yok</div>`+(s.son_olay?`<div class="a">Son olay: <b>${e(s.son_olay.metin)}</b> · ${e(s.son_olay.saat.slice(5,16))} (${sure(s.son_olay.once_sn)} önce)</div>`:'');
  if(f)ana+=`<div class="a">Son faz: <b>${e(f.ad)}</b> · ${e(f.faz_adi)} ${f.rc?'<span class="no">✗ çıkış '+f.rc+'</span>':'<span class="ok">✓</span>'} · ${sure(f.sure_sn)}${f.hedef?' · '+f.biten+'/'+f.hedef:''}</div>`;
 }
 if(s.zincir){
  const z=s.zincir;
  ana+=`<div class="a" style="margin-top:8px">${s.etkin?'Zincir':'Son zincir'}: başladı ${e(z.basladi.slice(5,16))} · ${sure(z.gecen_sn)} ${s.etkin?'sürüyor':'önce'}</div><ul class="plan" aria-label="Zincirdeki modeller">`+
   z.plan.map(p=>{const simdi=f&&f.canli&&f.etiket===p.etiket;let c='',t;
    if(p.acilmadi){c='hata';t='✗ açılamadı'}else if(simdi){c='simdi';t='▶ şimdi: '+FAZ_KISA[f.faz]+(p.biten.length?' · ✓ '+p.biten.map(x=>FAZ_KISA[x]||x).join(', '):'')}
    else if(p.biten.length||p.hatali.length){t=(p.biten.length?'✓ '+p.biten.map(x=>FAZ_KISA[x]||x).join(', '):'')+(p.hatali.length?' ✗ '+p.hatali.map(x=>FAZ_KISA[x]||x).join(', '):'');if(p.hatali.length)c='hata'}
    else t=s.etkin?'… sırada':'— koşulmadı';
    return `<li class="${c}"><b>${e(p.ad)}</b> — ${e(t)}</li>`}).join('')+'</ul>';
 }
 ana+='</div>';
 const sist=`<div class="sk"><h3>SİSTEM</h3><div class="d">${d.bellek_bos_yuzde!=null?'%'+d.bellek_bos_yuzde:'—'}</div><div class="a">boş bellek</div>`+
  `<div class="d" style="margin-top:8px">${e(d.guc.deger||'—')}</div><div class="a">${e(d.guc.alt||'')}</div></div>`;
 const m0k=motorKart(m0,':8000 · HAT MODELİ').replace('</div></div>',`</div><div class="a">hat işleri: ${s.hat_isleri.length?e(s.hat_isleri.map(x=>'#'+x).join(', ')):'—'}</div></div>`);
 let alt='';
 if(f){
  const baslik=f.canli?'Bu fazın son sonuçları':'Son fazın sonuçları';
  alt+=`<div class="kutu"><h3>${baslik} — ${e(f.ad)} · ${e(f.faz_adi)}</h3>`+(f.son.length?`<table><thead><tr><th scope="col">Saat</th><th scope="col">Görev</th><th scope="col">Deneme</th><th scope="col">Sonuç</th><th scope="col">Süre</th><th scope="col">Token</th></tr></thead><tbody>`+
   f.son.map(r=>`<tr><td>${e(r.saat)}</td><td>${e(r.gorev)}</td><td>${e(r.deneme)}</td><td>${isr(r.ok,r.kismi)} ${e(r.sonuc)}${r.kesildi?' <span class="yari" title="token sınırında kesildi">✂ kesildi</span>':''}</td><td>${sure(r.sure)}</td><td>${tr(r.tok)}</td></tr>`).join('')+'</tbody></table>':'<div class="a">bu fazda henüz biten deneme yok</div>')+'</div>';
  alt+=`<div class="kutu"><h3>Canlı log — ${e(f.log_dosya)}</h3><pre>${e(f.log.join('\n'))||'—'}</pre>`;
 }else alt+='<div class="kutu"><h3>Faz</h3><div class="a">zincir logunda faz yok</div></div><div class="kutu">';
 alt+=`<h3 style="margin-top:12px">Zincir süreçleri (çalışan / kuyrukta bekleyen)</h3>`+(s.kuyruk.length?'<ul class="kuyruk">'+s.kuyruk.map(q=>`<li><code>${e(q.betik)}</code> ${e(q.arg)} <span style="color:var(--kt3)">· ${e(q.sure)} · pid ${q.pid}</span></li>`).join('')+'</ul>':'<div class="a" style="color:var(--kt3);font-size:12px">çalışan zincir süreci yok</div>')+'</div>';
 document.getElementById('simdi').innerHTML=`<div class="simdi-izgara">${ana}${motorKart(m1,':8001 · TEST MODELİ')}${m0k}${sist}</div><div class="simdi-alt">${alt}</div>`;
 const oz=s.yarim?'Zincir yarıda kalmış':f&&f.canli?`${f.ad} ${f.faz_adi} koşuyor`:s.etkin?'Zincir hazırlıkta':'Boşta';
 if(oz!==sonOzet){document.getElementById('simdi-ozet').textContent=oz;sonOzet=oz}
 document.getElementById('simdi-zaman').textContent='her '+d.yenile_sn+' sn yenilenir · son '+d.zaman;
}

function zorHucre(z,H,ilk){
 if(!z)return YOK.replace('class="yok"',`class="yok${ilk?' sol':''}"`);
 return `<td class="sayi${ilk?' sol':''}"><b>${z.tam}/${H}</b> tam<span class="alt">%${tr(z.test,1)} test · ${z.n}/${H} deneme${z.n<H?' · kısmi':''}</span></td>`;
}
function gorHucre(g,tur,ilk){
 const x=g&&g[tur];if(!x)return YOK.replace('class="yok"',`class="yok${ilk?' sol':''}"`);
 const p=v=>v?tr(v.puan,2):'—';
 return `<td class="sayi${ilk?' sol':''}"><b>${p(x.none)} → ${p(x.high)}</b><span class="alt">deneme ${x.none?x.none.n:0} · ${x.high?x.high.n:0}</span></td>`;
}
function hatHucre(h,k,ilk){
 const x=h&&h[k];if(!x)return YOK.replace('class="yok"',`class="yok${ilk?' sol':''}"`);
 return `<td class="sayi${ilk?' sol':''}">${isr(x.gecen===x.toplam,x.gecen>0)} <b>${x.gecen}/${x.toplam}</b> hazır<span class="alt">${sure(x.sure)} · ${x.tur} tur</span></td>`;
}
function benchHucre(b,k,ilk){
 const x=b[k],c=ilk?' sol':'';if(!x)return YOK.replace('class="yok"',`class="yok${c}"`);
 if(x.hata)return `<td class="${c}"><span class="no">✗</span> HATA</td>`;
 if(k==='S1')return `<td class="hiz${c}">${tr(x.tek,1)}<span class="alt">4'lü toplam ${tr(x.dort,1)}</span></td>`;
 const dg=typeof x.dogru==='boolean'?(x.dogru?'doğru':'yanlış'):e(x.dogru??'?');
 return `<td class="sayi${c}">${x.ok==null?'':isr(x.ok,false)+' '}${dg}<span class="alt">${sure(x.sure)}${x.istem?' · '+Math.round(x.istem/1000)+'K istem':''}</span></td>`;
}
function enerjiHucre(g){
 if(!g||!g.length)return YOK.replace('class="yok"','class="yok sol"');
 return '<td class="sayi sol">'+g.map((x,i)=>`${i?'<span class="alt" style="margin-top:4px">':''}<b>${tr(x.tok_kj,1)}</b>${i?' — ':'<span class="alt">'}${e(x.kaynak)} · ${tr(x.ort_w,1)} W${x.kismi?' · kısmi':''}${x.arsiv?' <span class="arsiv" title="Güç ölçümü artık okunamıyor; değer daha önce ölçülüp K/kalici altına kaydedildi">arşiv</span>':''}</span>`).join('')+'</td>';
}
function matris(satirlar,kolonlar,hucre,bas){
 return `<table class="matris"><thead><tr><th scope="col">${bas}</th>${kolonlar.map(k=>`<th scope="col">${e(k.replace('_',' #'))}</th>`).join('')}</tr></thead><tbody>`+
  satirlar.map(s=>`<tr><th scope="row" style="font-weight:400">${e(s.gorev)}</th>${kolonlar.map(k=>`<td>${s.hucre[k]?hucre(s.hucre[k]):'<span style="color:var(--kt3)" aria-label="yok">—</span>'}</td>`).join('')}</tr>`).join('')+'</tbody></table>';
}
function detayCiz(etiket){
 const d=DETAY[etiket];if(!d)return '<div class="a">yükleniyor…</div>';
 const kol=ef=>ef.flatMap(x=>Array.from({length:d.ornek},(_,i)=>`${x}_${i+1}`));
 const zk=kol(d.eforlar),gk=kol(d.gorsel_eforlar);
 const zorV=d.zor.some(s=>Object.keys(s.hucre).length), gorV=d.gorsel.some(s=>Object.keys(s.hucre).length);
 let h='<div class="detay-izgara">';
 h+=`<div class="kutu"><h3>Zor kod testi — görev × deneme (geçen / toplam gizli test)</h3>`+(zorV?matris(d.zor,zk,x=>`<span title="${sure(x.sure)} · ${tr(x.tok)} token${x.bitis?' · bitiş '+e(x.bitis):''}">${isr(x.tam,x.gecen>0)} ${x.gecen??'?'}/${x.toplam??'?'}${x.bitis==='length'?' ✂':''}${x.zaman_asimi?' ⏱':''}</span>`,'Görev'):'<div class="a">ölçülmedi</div>')+'</div>';
 h+=`<div class="kutu"><h3>Görsel test — görev × deneme (puan 0–1)</h3>`+(gorV?matris(d.gorsel,gk,x=>x.puan!=null?`<span title="${sure(x.sure)} · ${tr(x.tok)} token">${isr(x.puan>=0.99,x.puan>0)} ${tr(x.puan,2)}</span>`:`<span class="no" title="${e(x.hata||'')}">✗ hata</span>`,'Görev'):'<div class="a">ölçülmedi</div>')+'</div>';
 h+=`<div class="kutu"><h3>Gerçek işler (hat) — iş bazında${d.hat_klasor?' · sonuc/'+e(d.hat_klasor):''}</h3>`+(d.hat.length?'<table><thead><tr><th scope="col">Bölüm</th><th scope="col">İş</th><th scope="col">Durum</th><th scope="col">Tur</th><th scope="col">Süre</th><th scope="col">Kontroller</th></tr></thead><tbody>'+
  d.hat.map(x=>`<tr><td>${e(x.bolum)}</td><td>${e(x.is)}</td><td>${x.durum==='hazir'?'<span class="ok">✓</span> hazır':'<span class="no">✗</span> '+e(x.durum==='basarisiz'?'başarısız':x.durum)}</td><td>${e(x.tur)}</td><td>${sure(x.sure)}</td><td>${Object.entries(x.kontroller).map(([k,v])=>(v?'<span class="ok">✓</span> ':'<span class="no">✗</span> ')+e(k)).join(' · ')}</td></tr>`).join('')+'</tbody></table>':'<div class="a">ölçülmedi</div>')+'</div>';
 const b=d.bench,bt=[];
 if(b.S1&&!b.S1.hata)bt.push(`<b>S1</b> tek ${tr(b.S1.tek,1)} · 4'lü toplam ${tr(b.S1.dort,1)} tok/s`);
 for(const k of ['S2','S3'])if(b[k])bt.push(b[k].hata?`<b>${k}</b> <span class="no">✗ HATA</span>`:`<b>${k}</b> ${b[k].ok==null?'':isr(b[k].ok,false)} ${e(typeof b[k].dogru==='boolean'?(b[k].dogru?'doğru':'yanlış'):b[k].dogru)} · ${sure(b[k].sure)} · ${tr(b[k].istem)} token istem`);
 if(b.S6)bt.push(b.S6.hata?'<b>S6</b> <span class="no">✗ HATA</span>':`<b>S6</b> Türkçe: harfiyen kopya ${b.S6.kopya}/3 · çöküş ${b.S6.cokus} · yabancı harf ${b.S6.cjk}`);
 const ka=d.kalici&&d.kalici.alanlar?Object.keys(d.kalici.alanlar):[];
 h+=`<div class="kutu"><h3>Hız testi (bench)${b.klasor?' · sonuc/'+e(b.klasor):''}</h3>`+(bt.length?'<ul class="kuyruk">'+bt.map(x=>`<li>${x}</li>`).join('')+'</ul>':'<div class="a">ölçülmedi</div>')+
  `<h3 style="margin-top:12px">Kimlik</h3><div class="a" style="word-break:break-all">${e(d.kimlik||'—')}</div>`+
  `<div class="a">Arşivlenmiş meta: ${ka.length?e(ka.join(', '))+' · '+e(d.kalici.guncellendi):'yok'}</div></div>`;
 return h+'</div>';
}
function tabloCiz(d){
 const ZH=d.modeller[0]?d.modeller[0].zor_hedef:0;
 let h=`<thead><tr><th scope="col" rowspan="2">Model</th><th scope="colgroup" colspan="3" class="grup">Hız testi (bench)</th><th scope="colgroup" colspan="2" class="grup">Zor kod testi (tam çözüm / ${ZH})</th><th scope="colgroup" colspan="2" class="grup">Görsel test (none → high)</th><th scope="colgroup" colspan="2" class="grup">Gerçek işler</th><th scope="col" rowspan="2" class="sol">Enerji<br>tok / kJ</th></tr>`+
  `<tr><th scope="col" class="sol">S1 tok/s<br>tek · 4'lü</th><th scope="col">S2 uzun istem</th><th scope="col">S3 iğne</th><th scope="col" class="sol">Düşünmesiz</th><th scope="col">Düşünmeli</th><th scope="col" class="sol">SVG</th><th scope="col">HTML</th><th scope="col" class="sol">S4 · 6 iş sırayla</th><th scope="col">S5 · 4 zor iş birlikte</th></tr></thead><tbody>`;
 for(const r of d.modeller){
  const id=kimlikId(r.etiket),ac=ACIK.has(r.etiket);
  const rz=(r.etkin?'<span class="mr" data-r="EN HIZLI">● KOŞUYOR</span>':'')+(r.hattaki?'<span class="mr" data-r="HATTAKİ">HATTAKİ</span>':'');
  const zEf=r.zor_efor||[];
  h+=`<tr class="${r.etkin?'etkin':r.hattaki?'hat':''}"><th scope="row"><button class="ac" type="button" aria-expanded="${ac}" aria-controls="${id}" data-e="${e(r.etiket)}"><span aria-hidden="true">${ac?'▾':'▸'}</span> <b>${e(r.ad)}</b></button>${rz}`+
   `<span class="alt">${e(r.etiket)} · Splash ${e(r.motor||'?')}${r.kurulu===false?' · <span class="sil">model dosyası silindi</span>':''}${r.kaynak==='otomatik'?' · otomatik eklendi':''}</span></th>`+
   benchHucre(r.bench,'S1',true)+benchHucre(r.bench,'S2')+benchHucre(r.bench,'S3')+
   (zEf.includes('none')?zorHucre(r.zor.none,ZH,true):'<td class="yok sol">koşulmaz</td>')+(zEf.includes('high')?zorHucre(r.zor.high,ZH):'<td class="yok">koşulmaz</td>')+
   gorHucre(r.gorsel,'svg',true)+gorHucre(r.gorsel,'html')+hatHucre(r.hat,'S4',true)+hatHucre(r.hat,'S5')+enerjiHucre(r.enerji)+'</tr>';
  if(ac)h+=`<tr class="detay" id="${id}"><td colspan="11">${detayCiz(r.etiket)}</td></tr>`;
 }
 const tb=document.getElementById('birlesik'),odak=document.activeElement&&document.activeElement.dataset?document.activeElement.dataset.e:null;
 tb.innerHTML=h+'</tbody>';
 if(odak){const b=tb.querySelector(`button[data-e="${CSS.escape(odak)}"]`);if(b)b.focus()}
 document.getElementById('tablo-not').textContent=`${d.modeller.length} model · kayıt defteri ${d.kayit.dosya.split('/').pop()}${d.kayit.hata?' · ⚠ '+d.kayit.hata:''} · satıra tıklayınca ayrıntı`;
}
function olayCiz(d){
 document.getElementById('olaylar').innerHTML=d.olaylar.map(o=>`<li class="${e(o.tur)}" title="${e(o.ham)}"><time datetime="${e(o.zaman.replace(' ','T'))}">${e(o.zaman.slice(8,10)+'.'+o.zaman.slice(5,7)+' '+o.zaman.slice(11,16))}</time><span>${e(o.metin)}</span></li>`).join('')||'<li>zincir logu boş</li>';
 document.getElementById('olay-not').textContent=`zincir_yeni.log · en yeni üstte · son ${d.olaylar.length} olay`;
}
async function detayGetir(et){try{const r=await fetch('/detay?etiket='+encodeURIComponent(et));if(r.ok)DETAY[et]=await r.json()}catch(_){}}
document.getElementById('birlesik').addEventListener('click',async ev=>{
 const b=ev.target.closest('button.ac');if(!b)return;const et=b.dataset.e;
 if(ACIK.has(et))ACIK.delete(et);else{ACIK.add(et);if(!DETAY[et]){tabloCiz(SON);await detayGetir(et)}}
 tabloCiz(SON);
});
let SON=null;
async function yenile(){
 let d;
 try{d=await (await fetch('/durum')).json()}catch(_){document.getElementById('zaman').textContent='panel sunucusuna ulaşılamıyor';setTimeout(yenile,5000);return}
 SON=d;
 document.getElementById('zaman').textContent='son güncelleme '+d.zaman;
 await Promise.all([...ACIK].map(detayGetir));
 for(const [ad,f] of [['şu an',simdiCiz],['tablo',tabloCiz],['zaman çizelgesi',olayCiz]]){try{f(d)}catch(x){console.error(ad,x)}}
 gucCiz(d.motorlar);
 setTimeout(yenile,(d.yenile_sn||5)*1000);
}
document.getElementById('birlesik-dipnot').innerHTML=[
 ['','Kapsam','Kayıt defterindeki (<b>modeller.json</b>) her model bir satır — dosyası silinmiş eski modeller dahil; yeni etiketler zincir logundan ve sonuç klasörlerinden kendiliğinden eklenir, hiçbir satır silinmez. <b>—</b> = ölçülmedi.'],
 ['h','Hız testi','bench.py: <b>S1</b> tek istek / 4 eşzamanlı toplam (tok/s) · <b>S2</b> ~92K+ token istemde 3 sabiti bulma · <b>S3</b> ~255K+ istemde iğne. Tek koşu, T=0,6 → varyanslı.'],
 ['','Zor kod testi','16 görev × 3 deneme / efor. <b>Tam</b> = görevin tüm gizli testleri geçti; alt satır geçen test yüzdesi. Satır açılınca görev × deneme matrisi.'],
 ['','Görsel test','Ortalama puan (0–1) düşünmesiz → düşünmeli. SVG = kurallara uyum, HTML = hedef ekran görüntüsüne benzerlik.'],
 ['','Gerçek işler','kos_hat.py: <b>S4</b> 6 iş sırayla, <b>S5</b> 4 zor iş aynı anda; hazır / toplam, toplam süre ve tur sayısı.'],
 ['','İşaretler','<span class="ok">✓</span> tam · <span class="yari">◐</span> kısmi · <span class="no">✗</span> başarısız · ✂ token sınırında kesildi · ⏱ zaman aşımı. Renk tek başına anlam taşımaz; her durumda işaret + metin vardır.'],
].map(([c,b,t])=>`<div class="${c}"><b>${b}</b> — ${t}</div>`).join('');
const GUC_SERI=[['top','Toplam (yonga)','#E6EBEF',2.2,4],['gpu','GPU','#F2A65A',1.5,2],['cpu','CPU','#43C2D6',1.5,1],['ane','ANE','#8A96A0',1.2,3]];
async function gucCiz(motorlar){
 let g;try{g=await (await fetch('/guc')).json()}catch(_){return}
 document.getElementById('guc-dk').textContent=g.dk;
 document.getElementById('guc-motor').innerHTML=(motorlar||[]).map(m=>`:${m.port} ${e(m.durum)}${m.model?' · '+e(m.model):''}`).join(' &nbsp;|&nbsp; ')+(g.canli?'':' &nbsp;|&nbsp; <span style="color:#C0392B">powermetrics DURDU</span>');
 const svg=document.getElementById('guc-svg'), s=g.seri;
 if(!s.length){svg.innerHTML='<text x="500" y="110" text-anchor="middle">ölçülmedi (güç örneği yok)</text>';document.getElementById('guc-etiket').innerHTML='';return}
 const W=Math.max(300,svg.clientWidth||1000),Hh=220,sol=38,sag=24,alt=18,ust=8;svg.setAttribute('viewBox',`0 0 ${W} ${Hh}`);const t1=Date.now()/1000, t0=t1-g.dk*60;
 const ymax=Math.max(1,...s.map(r=>r[4]))/1000*1.1;
 const X=t=>sol+(t-t0)/(t1-t0)*(W-sol-sag), Y=v=>ust+(1-v/1000/ymax)*(Hh-ust-alt);
 let h='';
 for(let i=0;i<=4;i++){const v=ymax*i/4,y=ust+(1-i/4)*(Hh-ust-alt);h+=`<line x1="${sol}" x2="${W}" y1="${y}" y2="${y}" stroke="#2E3F52" stroke-width="1"/><text x="${sol-4}" y="${y+4}" text-anchor="end">${v.toFixed(0)}W</text>`}
 for(let i=0;i<=g.dk;i+=Math.max(1,Math.round(g.dk/6))){const t=t0+i*60;h+=`<text x="${X(t)}" y="${Hh-4}" text-anchor="${i===g.dk?'end':'middle'}">${new Date(t*1000).toLocaleTimeString('tr',{hour:'2-digit',minute:'2-digit'})}</text>`}
 for(const [k,ad,renk,kal,i] of GUC_SERI){h+=`<polyline fill="none" stroke="${renk}" stroke-width="${kal}" vector-effect="non-scaling-stroke" points="${s.map(r=>X(r[0]).toFixed(1)+','+Y(r[i]).toFixed(1)).join(' ')}"/>`}
 svg.innerHTML=h;
 document.getElementById('guc-etiket').innerHTML=GUC_SERI.map(([k,ad,renk])=>{const o=g.ozet[k];return o?`<span><i style="background:${renk}"></i>${ad}: anlık <b>${o.anlik.toFixed(1)} W</b> · ort <b>${o.ort.toFixed(1)}</b> · tepe <b>${o.tepe.toFixed(1)}</b></span>`:''}).join('')+`<span>${s.length} örnek · ~${g.aralik_s} sn aralık</span>`;
}
yenile();
function gorselHucre(g,tur){
 const d=g&&g[tur]; if(!d)return '<td class="yok">ölçülmedi</td>';
 const p=x=>x?x.puan.toFixed(2):'—';
 return `<td class="sayi"><b>${p(d.none)} → ${p(d.high)}</b>${d.high?`<span class="alt">düşünmeli ${d.high.dk} dk/görev</span>`:''}<span class="alt">deneme: ${d.none?d.none.n:0} · ${d.high?d.high.n:0}</span></td>`;
}
function gucHucre(g,alan,bic){
 if(!g||!g.length)return '<td class="yok">ölçülmedi</td>';
 const not=x=>`${e(x.kaynak)} · ${x.sure_dk} dk · ${x.istek} deneme · pencere: ${e(x.pencere_kaynak)}${x.kismi?' · <b>kısmi</b> (pencerenin %'+Math.round(x.oran*100)+'\'i ölçüldü)':''}`;
 return `<td class="sayi">`+g.map((x,i)=>i?`<span class="alt" style="margin-top:6px"><b>${bic(x)}</b> — ${not(x)}</span>`:`${bic(x)}<span class="alt">${not(x)}</span>`).join('')+'</td>';
}
function karneCiz(k){
 const D=k.donanim, kartlar=[['SUNUCU',D.sunucu],['CPU',D.cpu],['BELLEK',D.bellek],['GPU',D.gpu],['DEPOLAMA',D.depolama],['YAZILIM',D.yazilim],['GÜÇ',D.guc]];
 document.getElementById('donanim').innerHTML=kartlar.map(([b,x])=>`<div class="dk" role="listitem"><h3>${b}</h3><div class="d${x.deger?'':' yok'}">${e(x.deger||'ölçülmedi')}</div><div class="a">${e(x.alt)}</div></div>`).join('');
 const H=k.zor_hedef, yok=(c='')=>`<td class="yok ${c}">ölçülmedi</td>`;
 const gb=mib=>(mib/1024).toFixed(1)+' GB';
 const satir=m=>{
  const p=m.param, L=m.log, z=m.zor, u=m.uretim, f=m.prefill;
  const rz=m.rozetler.map(r=>`<span class="mr" data-r="${e(r)}">${e(r)}</span>`).join('');
  const dogal=L.dogal||(p&&p.dogal_baglam);
  const zt=x=>x?`${x.tam}`:'—';
  const A=new Set(m.arsiv||[]),ar=k=>A.has(k)?'<span class="arsiv" title="Model dosyası artık yok; bu değer daha önce ölçülüp K/kalici altına kaydedildi">arşiv</span>':'';
  return `<tr class="${m.hattaki?'hat':''}"><td><b>${e(m.ad)}</b>${rz}<span class="alt">${e(m.kimlik)}</span></td>`+
   (p?`<td class="sayi">${p.toplam_b}B / ${p.aktif_b}B${p.devralindi?' †':''}${ar('param')}<span class="alt">+${p.ple_b}B PLE · ${e(p.uzman)} uzman</span></td>`:yok())+
   `<td>${e(m.kuant)}<span class="alt">${e(m.bicim)}</span></td>`+
   (m.disk_gb!=null?`<td class="sayi">${m.disk_gb} GB${ar('disk_gb')}</td>`:'<td class="yok">silindi</td>')+
   `<td>${e(m.motor)}</td>`+
   (L.sunulan?`<td class="sayi">${e(L.sunulan)} / ${dogal?Math.round(dogal/1024)+'K':'—'}${ar('log')}</td>`:yok())+
   (L.uzman_mib?`<td class="sayi">${gb(L.uzman_mib)}${ar('log')}<span class="alt">${e(L.uzman_kip)}${L.ple_ssd_mib?' · PLE '+gb(L.ple_ssd_mib)+' SSD':''}</span></td>`:yok())+
   (u?`<td class="hiz">${u.tek}${ar('uretim')}<span class="alt">4 eşzamanlı toplam ${u.dort}</span></td>`:yok('hiz'))+
   (f?`<td class="hiz">${f.tok_s.toLocaleString('tr')}${ar('prefill')}<span class="alt">${Math.round(f.token/1000)}K istemde</span></td>`:yok('hiz'))+
   ((z.none||z.high)?`<td class="sayi"><b>${zt(z.none)} → ${zt(z.high)}</b> /${H}<span class="alt">tamamlanan: ${z.none?z.none.n:0} · ${z.high?z.high.n:0} /${H}</span></td>`:yok())+
   (z.high?`<td class="sayi">%${z.high.test}${z.high.n<H?'<span class="alt">kısmi</span>':''}</td>`:yok())+
   (z.high?`<td class="sayi">${z.high.dk}${z.high.n<H?'<span class="alt">kısmi</span>':''}</td>`:yok())+
   gorselHucre(m.gorsel,'svg')+gorselHucre(m.gorsel,'html')+
   gucHucre(m.guc,'ort_w',x=>x.ort_w.toLocaleString('tr')).replace(/<\/td>$/,ar('guc')+'</td>')+gucHucre(m.guc,'tok_kj',x=>x.tok_kj.toLocaleString('tr')).replace(/<\/td>$/,ar('guc')+'</td>')+'</tr>';
 };
 document.getElementById('karne-tablo').innerHTML='<thead><tr><th scope="col">Model</th><th scope="col">Parametre toplam / aktif</th><th scope="col">Kuantizasyon</th><th scope="col">Diskteki boyut</th><th scope="col">Motor</th><th scope="col">Bağlam sunulan / doğal</th><th scope="col">Uzman RAM</th><th scope="col" class="hiz">Üretim tok/s</th><th scope="col" class="hiz">Prefill tok/s</th><th scope="col">Zor test tam çözüm (<span lang="en">none → high</span>)</th><th scope="col">Geçen test % (<span lang="en">high</span>)</th><th scope="col">dk / görev (<span lang="en">high</span>)</th><th scope="col">Görsel SVG (<span lang="en">none → high</span>)</th><th scope="col">Görsel HTML (<span lang="en">none → high</span>)</th><th scope="col">Ort. güç (W)</th><th scope="col">Kod tok / kJ</th></tr></thead><tbody>'+k.modeller.map(satir).join('')+'</tbody>';
 const kay=[...new Set(k.modeller.filter(m=>m.uretim).map(m=>m.uretim.kaynak))].join(', ');
 const pkay=[...new Set(k.modeller.filter(m=>m.prefill).map(m=>m.prefill.kaynak))].join(', ');
 document.getElementById('karne-dipnot').innerHTML=[
  ['','Parametre',`Splash deposundaki GGUF başlığının tensör boyutlarından sayıldı. <b>Toplam</b> = PLE tablosu hariç tüm ağırlıklar (PLE ayrıca yazılı). <b>Aktif</b> = uzman dışı katmanlar + yönlendirilen uzmanlar × (kullanılan / toplam uzman); gömme tabloları (token_embd, per_layer_token_embd) hariç. <b>†</b> = bu nicemleme silindi; sayı aynı ailenin diskte duran GGUF'undan.`],
  ['','Diskteki boyut','Splash deposundaki hedef ağırlık dosyalarının gerçek boyutu (taslak model ve mmproj hariç). <b>silindi</b> = depoda yok.'],
  ['','Bağlam','<b>Sunulan</b>: serve logundaki <i>Ready · context</i> satırı. <b>Doğal</b>: logdaki <i>bound: model</i> penceresi (yoksa GGUF context_length).'],
  ['','Uzman RAM','Zor test serve logundaki <i>Routed experts</i> satırı. <b>SSD\'den akış</b> = uzmanların bir kısmı SSD\'den okunuyor. PLE = SSD\'de kalan katman-başı gömme tablosu.'],
  ['h','Üretim tok/s',`bench.py S1: tek istek, 1.500 token, uçtan uca (tamamlanan token / toplam süre, ilk token gecikmesi dahil); alt satır 4 eşzamanlı istek toplamı. Kaynak: ${e(kay)}. Zor test token/süresinden <b>türetilmez</b> (paralel + kuyruklu).`],
  ['h','Prefill tok/s',`Serve logunda motorun kendi <i>own prefill</i> süresi; yalnız önbelleksiz ≥${k.prefill_esik.toLocaleString('tr')} token ve o anda başka iş yokken (decode = 0, other prefill = 0). Logdaki ilk uygun istek alınır; istem uzunluğu alt satırda — farklı uzunluklar birebir kıyaslanmaz. Kaynak: ${e(pkay)}.`],
  ['','Zor test',`${k.zor_gorev} görev × örnek = ${H} deneme / efor. <b>Tam çözüm</b> = görevin tüm gizli testleri geçti. none → high: düşünmesiz → düşünmeli.`],
  ['','Geçen test % · dk/görev',`High koşularında geçen / toplam gizli test. <b>dk/görev</b> = high denemelerinin ortalama duvar süresi; ${k.zor_paralel??'?'} paralel istekle koşuldu, kuyruk ve paylaşım dahil — <b>hız ölçüsü değildir</b>.`],
  ['','Görsel test',`gorsel/sonuc/&lt;etiket&gt;/*/*/sonuc.json: ortalama puan (0–1) none → high, alt satırda düşünmeli (high) denemelerin ortalama süresi. <b>SVG puanı = kurallara uyum</b> (geçerli XML, viewBox, beklenen öğeler, boş olmayan render) — <b>güzellik değildir</b>. <b>HTML puanı = hedef ekran görüntüsüne piksel/yapı benzerliği</b> (SSIM + kenar + renk, konsol hatası cezası).`],
  ['','Güç ve tok/kJ',`<b>Yonga gücü</b> (powermetrics: CPU + GPU + ANE) — NVIDIA tablolarındaki <b>yalnız-GPU</b> güçle doğrudan kıyaslanamaz; boşta yonga gücü de dahildir. Pencere: <b>zor/görsel test</b> → faz logundaki 'basladi' → 'bitti' damgaları (faz logu yoksa serve logundaki ilk Started → son Done); token = o etiketin tüm sonuc.json tamamlama_token toplamı (düşünce dahil). Güç ölçümü pencerenin yalnız bir kısmını kapsıyorsa token o oranla ölçeklenir ve <b>kısmi</b> yazılır. <b>Hız testi</b> → serve logundaki kısa istemli isteklerin Started → Done aralıkları. sonuc.json dosya zamanları kullanılmaz (yeniden puanlama onları değiştirir). <b>tok/kJ</b> = token / (ort. güç × pencere süresi / 1000). Ölçüm başlangıcı: ${k.guc_ilk_ornek?new Date(k.guc_ilk_ornek*1000).toLocaleString('tr'):'—'}; öncesindeki koşular ölçülmedi.`],
 ].map(([c,b,t])=>`<div class="${c}"><b>${b}</b> — ${t}</div>`).join('');
 document.getElementById('karne-zaman').textContent='donanım + model meta açılışta ölçüldü · zor sonuçları '+new Date().toLocaleTimeString('tr');
}
let karneSaat=null;
async function karneYenile(){try{const k=await (await fetch('/karne')).json();karneCiz(k);if(!karneSaat)karneSaat=setInterval(karneYenile,k.yenile_sn*1000)}catch(_){document.getElementById('karne-zaman').textContent='karne alınamadı — yeniden deneniyor';setTimeout(karneYenile,5000)}}
karneYenile();

</script></body></html>"""


class Islem(BaseHTTPRequestHandler):
    def do_GET(self):
        yol, _, sorgu = self.path.partition("?")
        kod = 200
        if yol == "/detay":
            q = __import__("urllib.parse").parse.parse_qs(sorgu)
            d = detay((q.get("etiket") or [""])[0])
            kod = 200 if d else 404
            govde, tur = json.dumps(d or {"hata": "bilinmeyen etiket"}, ensure_ascii=False).encode(), "application/json"
        elif self.path == "/durum":
            govde, tur = json.dumps(durum(), ensure_ascii=False).encode(), "application/json"
        elif self.path.split("?")[0] == "/guc":
            q = __import__("urllib.parse").parse.parse_qs(self.path.partition("?")[2])
            try:
                dk = min(max(1, int(q.get("dk", [GUC_GRAFIK_DK])[0])), GUC_GRAFIK_AZAMI_DK)
            except ValueError:
                dk = GUC_GRAFIK_DK
            govde, tur = json.dumps(guc_seri(dk), ensure_ascii=False).encode(), "application/json"
        elif self.path == "/karne":
            govde, tur = json.dumps(karne(), ensure_ascii=False).encode(), "application/json"
        else:
            govde, tur = SAYFA.encode(), "text/html; charset=utf-8"
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(govde)

    def log_message(self, *a):
        pass


kayit_oku()  # defter yoksa tohumdan yazilir
kesif()
karne_sabit()  # donanim + model meta baslangicta (defterin karne satirlari degisince yeniden)
ThreadingHTTPServer((PANEL_ADRES, PANEL_PORT), Islem).serve_forever()
