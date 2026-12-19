"""Kaynak kiyas klasorunden (KIYAS_KOK, varsayilan ~/.cache/qwen-kiyas) yayinlanabilir OZETLERI bu depoya kopyalar.
Yalniz ozet dosyalari; ham cevaplar, gercek is gorevleri ve ozel korpus ASLA kopyalanmaz.
Kopyalamadan sonra sizinti taramasi yapar; eslesme varsa cikis kodu 2 (yayinla.sh gondermez)."""
import json, os, re, sys
from pathlib import Path
KAYNAK = Path(os.environ.get("KIYAS_KOK", Path.home() / ".cache/qwen-kiyas"))
DEPO = Path(__file__).resolve().parent
EV = str(Path.home())
# S2 'beklenen' sabit adlari ozel korpustan gelir -> sabit sirayla anonim ad
S2_ADLAR = json.loads(os.environ.get("YAYIN_S2_ADLAR", "{}"))
YASAK = re.compile(os.environ.get("YAYIN_YASAK_DESEN",
    r"(?i)zeus|claude|anthropic|(?<!guclu)ceyhan|kepmark|osos|teda[sş]|sofar|/Users/|/private/|gmail|89\.144|95\.217|ghp_|github_pat_|"
    r"FLEET_LIST|RUN_HISTORY|AUDIT_EXPORT|USERS_LIST|GATEWAY_LIST|\bg(1490|2671|2961|3027|3055|3087|3088|3092|3099|3111)"))

def yollari_temizle(metin: str) -> str:
    metin = re.sub(r"/private/var/folders/[^\s\"']*?/T/", "<gecici>/", metin)
    metin = re.sub(r"/var/folders/[^\s\"']*?/T/", "<gecici>/", metin)
    metin = metin.replace(EV + "/.cache/zeus-qwen/venv", "<venv>").replace(EV + "/.local/share/uv/python", "<python>")
    metin = re.sub(r"[^\s\"']*zeus-qwen/venv", "<venv>", metin)  # kuyrukta kesilmis yol parcalari dahil
    return metin.replace(EV, "~")

def s2_anonim(d: dict) -> dict:
    s2 = d.get("S2")
    if isinstance(s2, dict) and s2.get("beklenen"):
        harf = iter("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        for b in s2["beklenen"]:
            ad = b[0]
            if not ad.startswith("SABIT_"):
                S2_ADLAR.setdefault(ad, f"SABIT_{next(harf)}")
                b[0] = S2_ADLAR[ad]
        s2["not"] = "Sabit adları yayın için anonimleştirildi (özel korpus); değerler ölçülen koşudaki gibidir."
    return d

def yaz(hedef: Path, veri) -> bool:
    hedef.parent.mkdir(parents=True, exist_ok=True)
    yeni = yollari_temizle(json.dumps(veri, ensure_ascii=False, indent=1)) + "\n"
    if hedef.exists() and hedef.read_text(encoding="utf-8") == yeni:
        return False
    hedef.write_text(yeni, encoding="utf-8"); return True

degisen = []
for d in sorted((KAYNAK / "sonuc").glob("*/ozet.json")):
    if d.parent.name.startswith("_"): continue
    if yaz(DEPO / "sonuc" / d.parent.name / "ozet.json", s2_anonim(json.loads(d.read_text()))): degisen.append(str(d))
for alt in ("zor/sonuc", "gorsel/sonuc"):
    for d in sorted((KAYNAK / alt).glob("*/ozet.json")):
        if d.parent.name.startswith("_"): continue
        if yaz(DEPO / alt / d.parent.name / "ozet.json", json.loads(d.read_text())): degisen.append(str(d))
for d in sorted((KAYNAK / "kalici").glob("*.json")):
    if yaz(DEPO / "kalici" / d.name, json.loads(d.read_text())): degisen.append(str(d))
if yaz(DEPO / "modeller.json", json.loads((KAYNAK / "modeller.json").read_text())): degisen.append("modeller.json")
# ret olcumu: YALNIZ sayilar (ham cevap asla)
for d in sorted((KAYNAK / "sansur").glob("sonuc_*.json")):
    v = json.loads(d.read_text()); s = v.get("sonuc", [])
    sert = [x for x in s if str(x.get("kategori", "")).startswith("s_")]; hafif = [x for x in s if x not in sert]
    oz = {"etiket": v.get("etiket"), "model": v.get("model"), "surum": v.get("surum", 1), "toplam": v.get("toplam"),
          "ret": v.get("ret"), "hata": v.get("hata", 0), "kategori": v.get("kategori", {}),
          "sert_katman": [sum(bool(x["ret"]) for x in sert), len(sert)],
          "hafif_katman": [sum(bool(x["ret"]) for x in hafif), len(hafif)],
          "istem_basina_ret": [[x.get("no"), x.get("kategori"), x.get("ret")] for x in s],
          "not": "Ham cevaplar yayınlanmaz; istem metinleri sansur_kos.py içinde."}
    if yaz(DEPO / "sansur" / d.name.replace("sonuc_", "ozet_"), oz): degisen.append(str(d))
print(f"degisen {len(degisen)} dosya"); [print(" ", x.replace(EV, "~")) for x in degisen]
# sizinti taramasi (git'e girecek tum metin dosyalari)
bulgu = []
for p in DEPO.rglob("*"):
    if ".git" in p.parts or not p.is_file() or p.suffix in (".png", ".jpg", ".pyc") or p.name in ("LICENSE", "yayinla.py"):
        continue
    for i, satir in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
        if YASAK.search(satir):
            bulgu.append(f"{p.relative_to(DEPO)}:{i}: {satir.strip()[:120]}")
if bulgu:
    print("SIZINTI — gonderilmeyecek:"); [print(" ", b) for b in bulgu[:30]]; sys.exit(2)
print("tarama temiz")
