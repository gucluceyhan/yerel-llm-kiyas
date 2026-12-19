"""Koşum (harness) kıyası — ham koşu kayıtlarından yayına uygun özet üretir (harness/ozet.json).
Gerçek üretim kod tabanı işleri U1..U10 diye anonimleştirilir; dosya yolu, hata metni, yama yayınlanmaz.
Kural: aynı (tur, iş, koşum) için son kayıt geçerli; dışlanan koşum yayınlanmaz; zaman aşımı başarı sayılmaz.
Kullanım: python3 -I x1/harness_ozet.py  (girdi: HARNESS_KAYIT ya da ~/.cache/qwen-kiyas/harness/sonuc/kosu.jsonl)"""
import json
import os
from pathlib import Path

GIRDI = Path(os.environ.get("HARNESS_KAYIT", Path.home() / ".cache/qwen-kiyas/harness/sonuc/kosu.jsonl"))
CIKTI = Path(__file__).resolve().parent.parent / "harness" / "ozet.json"
# Yayın dışı yerel ayar: dışlanan koşumlar + talimatı testleri kırmızı bırakmak olan iş(ler) (talimata uyumla ayrıca puanlanır)
AYAR = json.loads(Path(os.environ.get("HARNESS_YAYIN_AYAR", GIRDI.parent.parent / "yayin_ayar.json")).read_text())
DISLA, KUSURLU = set(AYAR["disla"]), set(AYAR["kusurlu"])


def evet(v):
    return v in (True, "True")


def neden(d, r):
    """Kalma/aşım nedeni (yalnız sınıf adı; hata metni yayınlanmaz)."""
    if r["zaman_asimi"]:
        return "sure_asimi"
    if r["basari"]:
        return None
    if r["tip"] == "yeni":
        return "bos_birakti" if not d.get("gecen") else "gizli_test_eksik"
    k = d.get("kontroller") if isinstance(d.get("kontroller"), dict) else {}
    if any(not v for a, v in k.items() if a.startswith("ruff")):
        return "lint"
    if any(not v for a, v in k.items() if a.startswith("pytest")):
        return "test_kirmizi"
    if d.get("kapsam_disi"):
        return "kapsam_disi"
    return "diger"


son = {}
for satir in GIRDI.read_text().splitlines():
    d = json.loads(satir)
    son[(str(d["tur"]), d["gorev"], d["harness"])] = d

URETIM = sorted({g for (_, g, _), d in son.items() if d["tip"] != "yeni"})
AD = {g: f"U{i}" for i, g in enumerate(URETIM, 1)}
kosular = []
for (tur, gorev, h), d in sorted(son.items()):
    if h in DISLA:
        continue
    v = d.get("vekil") if isinstance(d.get("vekil"), dict) else {}
    r = {"tur": int(tur), "is": AD.get(gorev, gorev), "tip": "yeni" if d["tip"] == "yeni" else "uretim",
         "grup": d.get("grup"), "kosum": h, "basari": evet(d.get("basari")), "zaman_asimi": evet(d.get("zaman_asimi")),
         "sure_sn": round(float(d.get("sure_sn") or 0)), "istek": v.get("istek"), "giris_tok": v.get("giris"),
         "cikis_tok": v.get("cikis"), "dusunme_tok": v.get("dusunme"), "sayilmaz": gorev in KUSURLU}
    if r["tip"] == "yeni":
        r.update(gecen=d.get("gecen"), toplam=d.get("toplam"))
    r["neden"] = neden(d, r)
    kosular.append(r)

CIKTI.parent.mkdir(exist_ok=True)
CIKTI.write_text(json.dumps({"aciklama": "Aynı yerel model + aynı motor, 7 koşum (harness), 16 iş x 2 tur. "
                             "U1..U10 = gerçek bir üretim kod tabanından işler (görev metinleri yayınlanmaz). "
                             "sayilmaz=true: talimatı testleri kırmızı bırakmak olan iş; talimata uyumla ayrıca puanlandı.",
                             "kosular": kosular}, ensure_ascii=False, indent=1))
print(CIKTI, len(kosular))
