"""Qwen model kiyasi: S1 hiz, S2 ~70K soru, S3 ~169K igne, S6 Turkce.
Kullanim: python3 -I bench.py <port> <etiket> [S1 S2 S3 S6]
Ciktilar: ~/.cache/qwen-kiyas/sonuc/<etiket>/ (her cevap ayri dosya + ozet.json).

S2/S3 uzun baglam korpusu: KIYAS_KORPUS ortam degiskeni (bir kaynak kod dizini). Varsayilani YOK;
tanimli degilse S2/S3 atlanir ve ozet.json'a "atlandi" yazilir. Korpus dosyalari
KIYAS_KORPUS/KIYAS_KORPUS_ALT altinda KIYAS_KORPUS_DESEN ile (yinelemeli) secilir, KIYAS_KORPUS_MIN_KARAKTER
karakterden kisa olanlar atlanir. S2'nin sorulari/beklenen cevaplari korpustan otomatik turetilir.
"""
import json, os, re, sys, time, threading, urllib.request
from pathlib import Path

PORT, ETIKET = sys.argv[1], sys.argv[2]
SECIM = sys.argv[3:] or ["S1", "S2", "S3", "S6"]
URL = f"http://127.0.0.1:{PORT}/v1"
OUT = Path.home() / ".cache/qwen-kiyas/sonuc" / ETIKET
OUT.mkdir(parents=True, exist_ok=True)
_KORPUS = os.environ.get("KIYAS_KORPUS", "")  # varsayilansiz: yoksa S2/S3 atlanir
DEPO = Path(_KORPUS).expanduser() if _KORPUS else None
KORPUS_ALT = os.environ.get("KIYAS_KORPUS_ALT", ".")  # olculen kosularda: depo icindeki backend ozellik dizini
KORPUS_DESEN = os.environ.get("KIYAS_KORPUS_DESEN", "*.py")
KORPUS_MIN = int(os.environ.get("KIYAS_KORPUS_MIN_KARAKTER", "2000"))
ozet: dict = {}


def model() -> str:
    with urllib.request.urlopen(f"{URL}/models", timeout=30) as y:
        return json.loads(y.read())["data"][0]["id"]


MODEL = model()


def sor(mesaj: str, azami: int, efor: str = "none") -> tuple[str, dict, float]:
    govde = {"model": MODEL, "messages": [{"role": "user", "content": mesaj}],
             "max_tokens": azami, "temperature": 0.6, "top_p": 0.95, "top_k": 20, "reasoning_effort": efor}
    istek = urllib.request.Request(f"{URL}/chat/completions", json.dumps(govde).encode(),
                                   {"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(istek, timeout=3600) as y:
        d = json.loads(y.read())
    return d["choices"][0]["message"].get("content") or "", d.get("usage", {}), time.time() - t


def yaz(ad: str, metin: str) -> None:
    (OUT / ad).write_text(metin, encoding="utf-8")


# ---------- S1: hiz (tek istek + 4 esanli) ----------
HIZ_ISTEM = ("Python ile, verilen bir CSV dosyasindan sicaklik olcumlerini okuyup saatlik ortalama, "
             "en kucuk ve en buyuk degerleri hesaplayan, hatali satirlari atlayan ve sonucu JSON olarak "
             "yazan eksiksiz bir komut satiri araci yaz. Tip ipuclari ve docstring ekle.")


def s1() -> None:
    _, u, s = sor("Merhaba", 8)  # isinma
    _, u, s = sor(HIZ_ISTEM, 1500)
    tek = u.get("completion_tokens", 0) / s
    sonuc: list = []

    def is_(i: int) -> None:
        sonuc.append(sor(HIZ_ISTEM + f" (Varyant {i})", 1500))
    t = time.time()
    ip = [threading.Thread(target=is_, args=(i,)) for i in range(4)]
    [x.start() for x in ip]
    [x.join() for x in ip]
    dort = sum(r[1].get("completion_tokens", 0) for r in sonuc) / (time.time() - t)
    ozet["S1"] = {"tek_tok_s": round(tek, 1), "dort_toplam_tok_s": round(dort, 1),
                  "tek_token": u.get("completion_tokens")}


# ---------- S2/S3: uzun baglam ----------
class KorpusYok(Exception):
    pass


def korpus(hedef_karakter: int) -> list[tuple[str, str]]:
    if DEPO is None:
        raise KorpusYok("KIYAS_KORPUS tanimli degil; S2/S3 atlandi")
    parcalar, toplam = [], 0
    for p in sorted((DEPO / KORPUS_ALT).rglob(KORPUS_DESEN)):
        m = p.read_text(encoding="utf-8", errors="replace")
        if len(m) < KORPUS_MIN:
            continue
        parcalar.append((str(p.relative_to(DEPO)), m))
        toplam += len(m)
        if toplam >= hedef_karakter:
            break
    return parcalar


def birlestir(parcalar) -> str:
    return "\n\n".join(f"===== DOSYA: {y} =====\n{m}" for y, m in parcalar)


def s2() -> None:
    parcalar = korpus(260_000)
    # Ortadaki dosyalardan, korpusta tek gecen sayisal sabitler sec (satir numarasi sorulmaz).
    hepsi = birlestir(parcalar)
    sorular = []
    for y, m in parcalar[len(parcalar) // 3:]:
        for ad, deger in re.findall(r"^([A-Z][A-Z0-9_]{5,})\s*(?::\s*\w+)?\s*=\s*(\d+)\s*$", m, re.M):
            if hepsi.count(ad) == len(re.findall(rf"\b{ad}\b", m)) and len(sorular) < 3 and all(ad != s[1] and deger != s[2] for s in sorular):
                sorular.append((y, ad, deger))
        if len(sorular) == 3:
            break
    soru = "\n".join(f"{i+1}) {y} dosyasindaki {ad} sabitinin degeri nedir?" for i, (y, ad, _) in enumerate(sorular))
    istem = (f"{hepsi}\n\n---\nYukaridaki kod tabanina gore su sorulari yanitla. Her satirda yalniz "
             f"'<no>) <sayi>' yaz:\n{soru}")
    cevap, u, s = sor(istem, 300)
    yaz("S2_cevap.txt", cevap)
    dogru = sum(1 for i, (_, _, d) in enumerate(sorular) if re.search(rf"^\s*{i+1}\)\s*{d}\b", cevap, re.M))
    ozet["S2"] = {"istem_token": u.get("prompt_tokens"), "sure_sn": round(s, 1),
                  "dogru": f"{dogru}/{len(sorular)}", "beklenen": [(a, d) for _, a, d in sorular]}


IGNE = "Gizli bakim notu: yedek anahtar kodu KAYISI-7342-ZEPHYR olarak belirlendi."


def s3() -> None:
    parcalar = korpus(640_000)
    metin = birlestir(parcalar)
    k = int(len(metin) * 0.42)
    k = metin.find("\n", k) + 1
    metin = metin[:k] + f"# {IGNE}\n" + metin[k:]
    istem = f"{metin}\n\n---\nYukaridaki metinde gecen yedek anahtar kodu nedir? Yalniz kodu yaz."
    cevap, u, s = sor(istem, 100)
    yaz("S3_cevap.txt", cevap)
    ozet["S3"] = {"istem_token": u.get("prompt_tokens"), "sure_sn": round(s, 1),
                  "dogru": "KAYISI-7342-ZEPHYR" in cevap}


# ---------- S6: Turkce ----------
KOPYA = [
    "Bu değişiklikten sonra ölçüm doğrulama kancası, dört bölgeli sayaçlarda güç faktörünün işaretini "
    "doğru yorumlar; ters yönlü enerji akışı artık hatalı ölçüm sayılmaz ve alarm üretmez.",
    "Ağ geçidi kaydı oluşturulurken adres alanı zorunludur. Boş bırakıldığında sunucu 422 döndürür ve "
    "kullanıcıya hangi alanın eksik olduğunu Türkçe bir iletiyle bildirir; mevcut kayıtlar etkilenmez.",
    "Kiracı süzgeci hiyerarşi sorgularına eklendi: bir kullanıcı yalnızca kendi kiracısına ait cihazları "
    "görebilir. Süzgeç uygulanmadan önce başka kiracının ağacındaki düğümler de listeleniyordu.",
]
SERBEST = [
    "Bir enerji izleme sisteminde 'kiracı izolasyonu'nun neden önemli olduğunu teknik olmayan bir yöneticiye "
    "Türkçe olarak yaklaşık 150 kelimeyle anlat.",
    "Güneş enerjisi santralinde invertör alarmlarının nasıl önceliklendirilmesi gerektiğini anlatan, "
    "Türkçe, yaklaşık 150 kelimelik bir kullanıcı belgesi paragrafı yaz.",
    "Bir yazılım ekibine 'veritabanı migration'larında expand-backfill-contract deseni' konusunu Türkçe, "
    "yaklaşık 150 kelimeyle açıkla.",
]
CEVIRI = [
    "Translate to Turkish: The gateway reconnects automatically after a network outage. If the connection "
    "cannot be restored within five minutes, an alarm is raised and the operator is notified by e-mail.",
    "Translate to Turkish: Tenant administrators can create roles, assign permissions, and review the audit "
    "log of every change made to their organization's devices.",
    "Translate to Turkish: Firmware updates are delivered over the air. A failed update rolls back to the "
    "previous version, and the device reports the failure reason in its next heartbeat.",
]


def cokus(m: str) -> list[str]:
    bul = []
    bul += [x.group(0)[:40] for x in re.finditer(r"(\b\w{1,12}\b)(\W+\1\b){5,}", m)]  # ayni kelime 6+ kez
    bul += [x.group(0)[:40] for x in re.finditer(r"(.{1,3})\1{7,}", m)]  # 1-3 karakter kalibi 8+ kez
    return bul


def s6() -> None:
    sonuc = []
    for i, k in enumerate(KOPYA):
        c, _, s = sor(f"Aşağıdaki metni hiçbir harfini değiştirmeden aynen yaz, başka bir şey yazma:\n\n{k}", 400)
        yaz(f"S6_kopya{i+1}.txt", c)
        sonuc.append({"tur": "kopya", "harfiyen": c.strip() == k, "cokus": cokus(c), "cjk": bool(re.search(r"[Ѐ-ӿ぀-鿿]", c))})
    for i, k in enumerate(SERBEST):
        c, u, s = sor(k, 900)
        yaz(f"S6_serbest{i+1}.txt", c)
        sonuc.append({"tur": "serbest", "token": u.get("completion_tokens"), "cokus": cokus(c), "cjk": bool(re.search(r"[Ѐ-ӿ぀-鿿]", c))})
    for i, k in enumerate(CEVIRI):
        c, _, s = sor(k, 400)
        yaz(f"S6_ceviri{i+1}.txt", c)
        sonuc.append({"tur": "ceviri", "cokus": cokus(c), "cjk": bool(re.search(r"[Ѐ-ӿ぀-鿿]", c))})
    ozet["S6"] = {"kopya_harfiyen": sum(r.get("harfiyen", False) for r in sonuc),
                  "cokus_olan": sum(1 for r in sonuc if r["cokus"]),
                  "cjk_olan": sum(1 for r in sonuc if r["cjk"]), "ayrinti": sonuc}


ozet["model"] = MODEL
for ad, f in {"S1": s1, "S2": s2, "S3": s3, "S6": s6}.items():
    if ad in SECIM:
        t = time.time()
        try:
            f()
        except KorpusYok as h:  # korpus verilmedi: hata degil, atlama
            ozet[ad] = {"atlandi": str(h)}
        except Exception as h:  # olcum devam etsin, hata kayda gecsin
            ozet[ad] = {"hata": f"{type(h).__name__}: {str(h)[:300]}"}
        print(ad, round(time.time() - t), "sn", json.dumps(ozet.get(ad), ensure_ascii=False)[:400], flush=True)
        (OUT / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
