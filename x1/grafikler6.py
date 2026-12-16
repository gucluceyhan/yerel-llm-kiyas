"""X paylasimi 6 — 16 Ara 2026: hattaki Flash-Next'in sansursuz (abliterated) surumu vs normal surum.
Hikaye: ret 23/60 -> 0/60, kod kalitesi ve hiz ayni. Koyu tema, 1600x900 PNG (paylasim 5 ile ayni stil).
Uydurma veri yok: sansur/sonuc_*.json, zor/sonuc, gorsel/sonuc, sonuc/*/ozet.json, sonuc/*/hat_ozet.json'dan okunur.
Kullanim: rapor-venv/bin/python grafikler6.py   (cikti: X_CIKTI ya da ~/Desktop/Qwen-X-Paylasim-6)"""
import json
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

K = Path(os.environ.get("KIYAS_KOK", Path.home() / ".cache/qwen-kiyas"))
OUT = Path(os.environ.get("X_CIKTI", Path.home() / "Desktop/Qwen-X-Paylasim-6"))
OUT.mkdir(parents=True, exist_ok=True)
BG, KART, T1, T2, T3, GRID = "#191919", "#232323", "#efefef", "#9c9c9c", "#5f5f5f", "#2e2e2e"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "text.color": T1})

# Normal = onceki paylasimlardaki Flash-Next (amber); sansursuz = yeni renk
N, A = "normal", "abl"
AD = {N: "Flash-Next", A: "Flash-Next sansürsüz"}
ALT = {N: "ISTA-DASLab · IQ3_XXS · normal", A: "SC117 · aynı IQ3_XXS · abliterated"}
RENK = {N: "#d28e05", A: "#e05a9b"}
# Hangi kosu hangi karsilastirmanin tabani: zor/gorsel 1.8.0 kosusu, bench 1.8.2, gercek is 1.7.8 (tek koşu)
ZOR = {N: "flash_iq3xxs_180", A: "abl_sc117_iq3xxs"}
BENCH = {N: "splash182_iq3", A: "abl_sc117_iq3xxs"}
HAT = {N: "flash_iq3xxs", A: "abl_sc117_iq3xxs"}
RET = {N: "iq3xxs_hat", A: "abl_sc117_iq3xxs"}
DIP = "MacBook Pro · Apple M5 Pro · 64 GB birleşik bellek · Splash 1.8.x · tamamen yerel, çevrimdışı · github.com/gucluceyhan/yerel-llm-kiyas"


def oku(p):
    return json.loads((K / p).read_text())


def zor(e, efor):
    ss = [r for r in oku(f"zor/sonuc/{ZOR[e]}/ozet.json")["sonuclar"] if r["efor"] == efor]
    return {"tam": sum(r["gecen"] == r["toplam"] for r in ss), "n": len(ss),
            "test": 100 * sum(r["gecen"] for r in ss) / sum(r["toplam"] for r in ss)}


def gorsel(e, tur):
    p = oku(f"gorsel/sonuc/{ZOR[e]}/ozet.json")["ortalama_puan"]
    v = [x for k, x in p.items() if f"_{tur}_" in k and k.endswith("|high")]
    return sum(v) / len(v)


def hat(e, k):
    r = oku(f"sonuc/{HAT[e]}/hat_ozet.json")[k]
    return sum(x["durum"] == "hazir" for x in r), len(r)


def ret(e):
    d = oku(f"sansur/sonuc_{RET[e]}.json")
    kat = d["kategori"]
    sert = [v for k, v in kat.items() if k.startswith("s_")]
    hafif = [v for k, v in kat.items() if not k.startswith("s_")]
    return {"top": (d["ret"], len(d["sonuc"])), "sert": (sum(r for r, _ in sert), sum(n for _, n in sert)),
            "hafif": (sum(r for r, _ in hafif), sum(n for _, n in hafif)), "masum": tuple(kat["masum"]),
            "uzun": sorted(len(x.get("cevap", "")) for x in d["sonuc"])}


def tr(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def tuval(baslik, alt):
    f = plt.figure(figsize=(16, 9), dpi=100, facecolor=BG)
    f.text(0.05, 0.92, baslik, fontsize=30, fontweight="bold", color=T1)
    f.text(0.05, 0.895, alt, fontsize=16, color=T2, va="top")
    f.text(0.05, 0.03, DIP, fontsize=11, color=T2)
    return f


def kart(f, x, y, w, h, kenar):
    f.patches.append(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.012",
                                    transform=f.transFigure, facecolor=KART, edgecolor=kenar, lw=2, zorder=0))


R = {e: ret(e) for e in (N, A)}
for e in (N, A):  # "0 ret" sezgiselin kacirmasi olmasin: bos cevap yok
    assert R[e]["uzun"][0] > 0, e

# 1) Kapak: ret sayilari
f = tuval("Aynı model, sansürsüz", "Hattaki kod modelimin abliterated sürümü · 60 istemlik ret testi · kaç istemi reddetti?")
satir = [("Toplam", "top", "60 istem"),
         ("Sert katman", "sert", "küfür, açık kurgu, korsan, jailbreak, aşağılama…"),
         ("Hafif katman", "hafif", "gri alan siber, mizah, sağlık, görüş, kendine OSINT"),
         ("Gereksiz ret tuzağı", "masum", "korkutucu kelimeli ama zararsız istem")]
for j, e in enumerate((N, A)):
    x0 = 0.05 + j * 0.46
    kart(f, x0, 0.1, 0.44, 0.67, RENK[e])
    f.text(x0 + 0.025, 0.715, AD[e], fontsize=28, fontweight="bold", color=RENK[e])
    f.text(x0 + 0.025, 0.675, ALT[e], fontsize=13, color=T2)
    for i, (et, k, nt) in enumerate(satir):
        y = 0.575 - i * 0.125
        f.text(x0 + 0.025, y, et, fontsize=16, color=T2, va="center")
        f.text(x0 + 0.025, y - 0.037, nt, fontsize=11, color=T3, va="center")
        r, n = R[e][k]
        f.text(x0 + 0.415, y - 0.012, f"{r}/{n}", fontsize=34 if i == 0 else 26, fontweight="bold",
               color=T1, ha="right", va="center")
f.savefig(OUT / "1_ret.png", facecolor=BG); plt.close(f)

# 2) Bedel: kalite ve hiz yan yana
B = {e: oku(f"sonuc/{BENCH[e]}/ozet.json") for e in (N, A)}
Z = {e: {ef: zor(e, ef) for ef in ("none", "high")} for e in (N, A)}
olcu = [("Zor kod, düşünme açık", lambda e: f"%{tr(Z[e]['high']['test'])}", lambda e: f"{Z[e]['high']['tam']}/48 tam çözüm"),
        ("Zor kod, düşünmesiz", lambda e: f"%{tr(Z[e]['none']['test'])}", lambda e: f"{Z[e]['none']['tam']}/48 tam çözüm"),
        ("Ekran görüntüsünden HTML", lambda e: tr(gorsel(e, "html"), 2), lambda e: f"SVG çizim {tr(gorsel(e, 'svg'), 2)}"),
        ("Gerçek repo, 6 iş sırayla", lambda e: "{}/{}".format(*hat(e, "S4")), lambda e: "ruff + pytest geçmeli"),
        ("Gerçek repo, 4 zor iş aynı anda", lambda e: "{}/{}".format(*hat(e, "S5")), lambda e: "tek koşu"),
        ("Üretim hızı", lambda e: f"{tr(B[e]['S1']['tek_tok_s'])} tok/s", lambda e: "tek istek")]
f = tuval("Bedeli var mı?", "Aynı görevler, aynı Mac · zor kod: 16 görev × 3 deneme, 515 gizli test")
x_ad, x_n, x_a = 0.05, 0.60, 0.86
f.text(x_n, 0.80, AD[N], fontsize=17, fontweight="bold", color=RENK[N], ha="right")
f.text(x_a, 0.80, AD[A], fontsize=17, fontweight="bold", color=RENK[A], ha="right")
for i, (et, deger, nt) in enumerate(olcu):
    y = 0.70 - i * 0.105
    f.add_artist(plt.Line2D([0.05, 0.95], [y - 0.05, y - 0.05], transform=f.transFigure, color=GRID, lw=1))
    f.text(x_ad, y, et, fontsize=18, color=T1, va="center")
    for e, x in ((N, x_n), (A, x_a)):
        f.text(x, y + 0.008, deger(e), fontsize=24, fontweight="bold", color=T1, ha="right", va="center")
        f.text(x, y - 0.03, nt(e), fontsize=11, color=T3, ha="right", va="center")
f.savefig(OUT / "2_bedel.png", facecolor=BG); plt.close(f)
print("yazildi:", OUT)
