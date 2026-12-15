"""X paylasimi 5 — 15 Ara 2026 gecesi: yeni adaylar (Inkling-2-Mini, QUASAR, Fable-5) vs hattaki Flash-Next.
Hikaye: bulmacada birinci olan model gercek iste birinci degil. Koyu tema, 1600x900 PNG.
Uydurma veri yok: zor/sonuc, gorsel/sonuc, sonuc/*/ozet.json, sonuc/*/hat_ozet.json ve karne JSON'dan okunur.
Kullanim: rapor-venv/bin/python grafikler5.py [karne.json]  (verilmezse http://127.0.0.1:8765/karne)"""
import json
import os
import sys
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

K = Path(os.environ.get("KIYAS_KOK", str(Path.home() / ".cache/qwen-kiyas")))
Z, G = K / "zor/sonuc", K / "gorsel/sonuc"
OUT = Path(os.environ.get("KIYAS_GRAFIK_CIKTI", str(Path.home() / "Desktop/Qwen-X-Paylasim-5")))
OUT.mkdir(parents=True, exist_ok=True)
BG, KART, T1, T2, T3, GRID = "#191919", "#232323", "#efefef", "#9c9c9c", "#5f5f5f", "#2e2e2e"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "text.color": T1,
                     "axes.labelcolor": T2, "xtick.color": T2, "ytick.color": T2, "axes.edgecolor": GRID})

# Renk modele sabit (onceki paylasimlarla ayni: Flash amber, Swift mor)
F, I, S, Q, FB = "flash_iq3xxs_180", "inkling2mini_q4km", "swift_iq3s", "quasar_iq3s", "fable5_q4km"
M = [  # etiket, ad, alt, renk, bench klasoru, hat klasoru
    (F, "Flash-Next", "Qwen3.8 · IQ3_XXS · 126B / 6.7B aktif", "#d28e05", "splash180_iq3", "flash_iq3xxs"),
    (I, "Inkling-2-Mini", "Q4_K_M · 26B / 2.7B aktif", "#00a888", "inkling2mini_q4km", "inkling2mini_q4km"),
    (S, "Swift", "Qwen4-35B-A3B · IQ3_S", "#9b6ef3", "swift_iq3s", None),
    (Q, "QUASAR", "Qwen4-35B-A3B · IQ3_S", "#338ced", "quasar_iq3s", None),
    (FB, "Fable-5", "Qwen4-35B-A3B kod ince ayarı · Q4_K_M", "#e76624", "fable5_q4km", None),
]
AD = {e: a for e, a, *_ in M}
RENK = {e: c for e, _, _, c, *_ in M}
DIP = "MacBook Pro · Apple M5 Pro (18 CPU / 20 GPU çekirdek) · 64 GB birleşik bellek · macOS 26.5.1 · Splash 1.8.0/1.8.1 · tamamen yerel, çevrimdışı"

kaynak = sys.argv[1] if len(sys.argv) > 1 else None
KARNE = json.loads(Path(kaynak).read_text() if kaynak else urllib.request.urlopen("http://127.0.0.1:8765/karne", timeout=10).read())
KM = {m["etiket"]: m for m in KARNE["modeller"]}


def zor(e, efor):
    ss = [json.loads(f.read_text()) for f in Z.glob(f"{e}/*/{efor}_*/sonuc.json")]
    ss = [x for x in ss if "gecen" in x]
    return {"tam": sum(x["tam_gecti"] for x in ss), "n": len(ss),
            "sifir": sum(x["gecen"] == 0 for x in ss),
            "test": 100 * sum(x["gecen"] for x in ss) / max(1, sum(x["toplam"] for x in ss)),
            "tok": sum(x.get("tamamlama_token") or 0 for x in ss) / max(1, len(ss)),
            "dk": sum(x.get("sure_sn") or 0 for x in ss) / max(1, len(ss)) / 60}


def gorsel(e, tur, efor):
    ss = [json.loads(f.read_text()) for f in (G / e).glob(f"*_{tur}_*/{efor}_*/sonuc.json")]
    ok = [x for x in ss if "puan" in x]
    return sum(x["puan"] for x in ok) / len(ok) if ok else None


V = {e: {ef: zor(e, ef) for ef in ("none", "high")} for e, *_ in M}
NB = {b: zor(f"{I}_b{b}", "none") for b in (1024, 2048)}
GV = {e: {(t, ef): gorsel(e, t, ef) for t in ("svg", "html") for ef in ("none", "high")} for e, *_ in M}
B = {e: json.loads((K / "sonuc" / d / "ozet.json").read_text()) for e, _, _, _, d, _ in M}
B[F] = {**json.loads((K / "sonuc/flash_iq3xxs/ozet.json").read_text()), "S1": B[F]["S1"]}  # S2/S3 1.7.8 kosusundan
H = {e: json.loads((K / "sonuc" / h / "hat_ozet.json").read_text()) for e, *_, h in M if h}
_FB_GGUF = K / "yerel/fable5_q4km/Qwen4-35B-A3B-Fable-5-Q4_K_M-PLE.gguf"  # karnede yok: birlestirilmis yerel dosya
DISK = {FB: _FB_GGUF.stat().st_size / 1e9} if _FB_GGUF.exists() else {}
GUC = {e: next((g for g in KM[e]["guc"] or [] if g["kaynak"] == "görsel test"), None) for e, *_ in M}


def tr(x, d=0):
    s = f"{x:,.{d}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def tuval(baslik, alt, w=16, h=9, dip=DIP):
    f = plt.figure(figsize=(w, h), dpi=100, facecolor=BG)
    f.text(0.05, 0.92, baslik, fontsize=30, fontweight="bold", color=T1)
    f.text(0.05, 0.895, alt, fontsize=16, color=T2, va="top", linespacing=1.4)
    f.text(0.05, 0.03, dip, fontsize=11, color=T2)
    return f


def sade(ax):
    ax.set_facecolor(BG)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(length=0, labelsize=13)


def kart(f, x, y, w, h, renk=KART, kenar=None):
    f.patches.append(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.012",
                                    transform=f.transFigure, facecolor=renk, edgecolor=kenar or renk, lw=2, zorder=0))


def hat(e, k):
    r = H[e][k]
    return sum(x["durum"] == "hazir" for x in r), len(r), H[e][f"{k}_toplam_sn"]


# 1) Kapak: bulmaca vs gercek is
f = tuval("Bulmacada birinci, işte değil", "Yeni aday Inkling-2-Mini, hattaki Flash-Next'e karşı · düşünme açık · aynı Mac, aynı görevler")
satir = [("Zor kod bulmacası: tam çözüm / 48", lambda e: f"{V[e]['high']['tam']}", "16 görev × 3 deneme, 515 gizli test"),
         ("Bulmaca başına süre", lambda e: f"{V[e]['high']['dk']:.1f} dk", "4 paralel istek altında"),
         ("Gerçek repo işi, 6 kolay iş", lambda e: "{}/{} · {} sn".format(*hat(e, "S4")), "sırayla · ruff + pytest geçmeli"),
         ("Gerçek repo işi, 4 zor iş", lambda e: "{}/{} · {} sn".format(*hat(e, "S5")), "aynı anda · en çok 3 tur düzeltme")]
for j, e in enumerate((F, I)):
    x0 = 0.05 + j * 0.46
    kart(f, x0, 0.1, 0.44, 0.67, kenar=RENK[e])
    f.text(x0 + 0.025, 0.715, AD[e], fontsize=30, fontweight="bold", color=RENK[e])
    f.text(x0 + 0.025, 0.675, M[j][2], fontsize=13, color=T2)
    for i, (et, fn, nt) in enumerate(satir):
        y = 0.575 - i * 0.125
        f.text(x0 + 0.025, y, et, fontsize=15, color=T2, va="center")
        f.text(x0 + 0.025, y - 0.037, nt, fontsize=11, color=T3, va="center")
        f.text(x0 + 0.415, y - 0.017, fn(e), fontsize=26, fontweight="bold", color=T1, ha="right", va="center")
f.savefig(OUT / "1_kapak.png", facecolor=BG); plt.close(f)

# 2) Zor test dumbbell: kapali -> acik, tam cozum /48
f = tuval("Zor kod bulmacası: 5 model",
          "16 görev × 3 deneme = 48 · tüm gizli testleri geçen çözüm sayısı · ○ düşünme kapalı → ● düşünme açık")
ax = f.add_axes([0.3, 0.2, 0.5, 0.57]); sade(ax)
for i, (e, ad, alt, c, *_) in enumerate(M):
    y = len(M) - 1 - i; n, h = V[e]["none"], V[e]["high"]
    ax.plot([n["tam"], h["tam"]], [y, y], color=c, lw=5, alpha=0.55, solid_capstyle="round", zorder=2)
    ax.scatter(n["tam"], y, s=260, facecolor=BG, edgecolor=c, linewidth=3, zorder=3)
    ax.scatter(h["tam"], y, s=340, color=c, zorder=4)
    ax.text(n["tam"] - 1.2, y, f"{n['tam']}", ha="right", va="center", fontsize=15, color=T2)
    ax.text(h["tam"] + 1.2, y, f"{h['tam']}", ha="left", va="center", fontsize=20, fontweight="bold", color=T1)
    yy = 0.2 + 0.57 * (y + 0.6) / (len(M) + 0.2)
    f.text(0.29, yy + 0.012, ad, ha="right", va="center", fontsize=17, color=c, fontweight="bold")
    f.text(0.29, yy - 0.022, alt, ha="right", va="center", fontsize=11, color=T2)
    f.text(0.82, yy, f"%{n['test']:.1f} → %{h['test']:.1f}", va="center", fontsize=14, color=T1)
f.text(0.82, 0.79, "geçen test", fontsize=13, color=T2)
ax.set_yticks([]); ax.set_xlim(0, 48); ax.set_ylim(-0.6, len(M) - 0.4)
ax.set_xticks([0, 12, 24, 36, 48]); ax.xaxis.grid(True, color=GRID, lw=1); ax.set_axisbelow(True)
f.text(0.05, 0.11, f"Inkling düşünme açıkken en çok tam çözümü üretti ({V[I]['high']['tam']}/48). Düşünme kapalıyken {V[I]['none']['sifir']} denemede "
       "hiç kod yazamadı — bir sonraki görselde neden olduğu var.", fontsize=13, color=T2)
f.savefig(OUT / "2_zor_test.png", facecolor=BG); plt.close(f)

# 3) Inkling "dusunme kapali" duzeltmesi
f = tuval("Inkling 'düşünme' talimatına uymuyor",
          "Düşünme kapalı istendiğinde de 8.192 token düşünüp koda geçemiyor · çözüm: sunucuda düşünce tavanı")
var = [("Tavan yok", V[I]["none"]), ("1.024 token tavan", NB[1024]), ("2.048 token tavan", NB[2048])]
paneller = [("Geçen test %", "test", 100, lambda v: f"%{v:.1f}"), ("Tam çözüm / 48", "tam", 48, lambda v: f"{v}"),
            ("Hiç kod yok (0 puan) / 48", "sifir", 48, lambda v: f"{v}")]
for p, (bas, k, ust, fmt) in enumerate(paneller):
    ax = f.add_axes([0.07 + p * 0.31, 0.25, 0.25, 0.47]); sade(ax)
    for i, (ad, v) in enumerate(var):
        ax.bar(i, v[k], 0.62, color=RENK[I], alpha=0.45 + 0.275 * i, edgecolor=BG, lw=2)
        ax.text(i, v[k] + ust * 0.025, fmt(v[k]), ha="center", fontsize=17, fontweight="bold", color=T1)
    if k == "test":
        ax.axhline(V[F]["none"]["test"], color=RENK[F], lw=2, ls="--")
        ax.text(2.45, V[F]["none"]["test"] + 2, f"Flash-Next %{V[F]['none']['test']:.1f}", ha="right", fontsize=12, color=RENK[F])
    ax.set_xticks(range(3)); ax.set_xticklabels([a.replace(" token", "\ntoken") for a, _ in var], fontsize=12)
    ax.set_ylim(0, ust * 1.12); ax.yaxis.grid(True, color=GRID, lw=1); ax.set_axisbelow(True)
    ax.set_title(bas, fontsize=15, color=T2, loc="left", pad=12)
f.text(0.05, 0.085, "Şablon 'none' bilgisini yalnızca 'Thinking effort level: 0' satırı olarak ekliyor; model buna uymuyor. "
       f"Tavanla görev başına süre {V[I]['none']['dk']:.1f} → {NB[2048]['dk']:.1f} dk.\nDüşünce tavanı = thinking_token_budget (Splash). "
       "Tavana gelince düşünce kapanır, model koda geçmek zorunda kalır.", fontsize=12, color=T2, linespacing=1.5)
f.savefig(OUT / "3_inkling_duzeltme.png", facecolor=BG); plt.close(f)

# 4) Gercek isler: is basina sure, gecti/kaldi
f = tuval("Gerçek repo işleri: bulmaca puanı yetmiyor",
          "Gerçek bir FastAPI projesinden 10 iş · model kodu yazar, ruff + pytest geçmezse en çok 3 tur düzeltir · çubuk: süre")
for p, (k, bas) in enumerate((("S4", "6 kolay iş, sırayla"), ("S5", "4 zor iş, aynı anda"))):
    ax = f.add_axes([0.07 + p * 0.47, 0.22, 0.42, 0.45]); sade(ax)
    isler = [r["is"] for r in H[F][k]]
    gen = 0.38
    for j, e in enumerate((F, I)):
        r = {x["is"]: x for x in H[e][k]}
        for i, g in enumerate(isler):
            x = i + (j - 0.5) * (gen + 0.03); d = r[g]
            ok = d["durum"] == "hazir"
            ax.bar(x, d["sure_sn"], gen, color=RENK[e] if ok else BG, edgecolor=RENK[e], lw=2, hatch=None if ok else "//")
            ax.text(x, d["sure_sn"] + (40 if k == "S5" else 4), "✓" if ok else "✗", ha="center", fontsize=15,
                    color=T1 if ok else "#e5484d", fontweight="bold")
    ax.set_xticks(range(len(isler))); ax.set_xticklabels([f"İş {i + 1}" for i in range(len(isler))], fontsize=12)  # ozel is no yayinlanmaz
    ax.yaxis.grid(True, color=GRID, lw=1); ax.set_axisbelow(True)
    ax.set_ylim(0, 2100 if k == "S5" else 160)
    gf, gi = hat(F, k), hat(I, k)
    ax.set_title(f"{bas} · sn\nFlash-Next {gf[0]}/{gf[1]} ({tr(gf[2])} sn) · Inkling {gi[0]}/{gi[1]} ({tr(gi[2])} sn)",
                 fontsize=14, color=T2, loc="left", pad=12)
for j, e in enumerate((F, I)):
    f.text(0.07 + j * 0.16, 0.81, f"■ {AD[e]}", fontsize=15, color=RENK[e], fontweight="bold")
f.text(0.39, 0.81, "dolu: geçti  ·  taralı ✗: 3 turda pytest geçmedi", fontsize=13, color=T2)
f.text(0.05, 0.085, "Bulmaca tek dosyalık ve kapalı; gerçek iş ~43K token bağlamı okumayı ve repodaki testlere uymayı istiyor.\n"
       "Tek koşu, 4 zor iş: tek bir iş farkı rastlantı olabilir. S5'in 3. işi iki modelde de geçmedi.", fontsize=12, color=T2, linespacing=1.5)
f.savefig(OUT / "4_gercek_is.png", facecolor=BG); plt.close(f)

# 5) Hiz + uzun baglam
f = tuval("Hız ve uzun bağlam", "Sol: üretim hızı (token/s) · Sağ: uzun istemde iğne bulma (S2 ~92–110K, S3 ~255–302K token)")
ax = f.add_axes([0.07, 0.23, 0.5, 0.49]); sade(ax)
gen = 0.36
for i, (e, ad, *_) in enumerate(M):
    t, d = B[e]["S1"]["tek_tok_s"], B[e]["S1"]["dort_toplam_tok_s"]
    ax.bar(i - gen / 2 - 0.02, t, gen, color=RENK[e], edgecolor=BG, lw=2)
    ax.bar(i + gen / 2 + 0.02, d, gen, color=RENK[e], alpha=0.45, edgecolor=RENK[e], lw=2, hatch="//")
    ax.text(i - gen / 2 - 0.02, t + 6, f"{t:.0f}", ha="center", fontsize=14, fontweight="bold", color=T1)
    ax.text(i + gen / 2 + 0.02, d + 6, f"{d:.0f}", ha="center", fontsize=14, fontweight="bold", color=T1)
ax.set_xticks(range(len(M))); ax.set_xticklabels([a for _, a, *_ in M], fontsize=13)
ax.set_ylim(0, 440); ax.yaxis.grid(True, color=GRID, lw=1); ax.set_axisbelow(True)
ax.set_title("dolu: tek istek   taralı: 4 eşzamanlı istek (toplam)", fontsize=14, color=T2, loc="left", pad=12)
f.text(0.62, 0.72, "Uzun bağlam", fontsize=15, color=T2)
for i, (e, ad, *_) in enumerate(M):
    y = 0.65 - i * 0.09; s2, s3 = B[e].get("S2", {}), B[e].get("S3", {})
    f.text(0.62, y, ad, fontsize=15, color=RENK[e], fontweight="bold", va="center")
    f.text(0.76, y, f"S2 {s2.get('dogru', '—')} · {s2.get('sure_sn', 0):.0f} sn", fontsize=14, color=T1, va="center")
    ok = s3.get("dogru")
    f.text(0.87, y, f"S3 {'✓' if ok else '✗'} · {s3.get('sure_sn', 0):.0f} sn", fontsize=14,
           color=T1 if ok else "#e5484d", va="center", fontweight="normal" if ok else "bold")
f.text(0.05, 0.085, "Inkling'in tokenizer'ı aynı metni ~%20 daha çok tokene bölüyor (S3: 302K). 302K istemde boş cevap döndü.\n"
       "Flash-Next S2/S3 değerleri Splash 1.7.8 koşusundan; hız 1.8.0.", fontsize=12, color=T2, linespacing=1.5)
f.savefig(OUT / "7_hiz_baglam.png", facecolor=BG); plt.close(f)

# 6) Teknik karne tablosu
f = tuval("Teknik karne", "Aynı makine, aynı motor, aynı görevler · MiniCPM5 test edilemedi: Splash 1.8.1 'minicpm5_moe' mimarisini desteklemiyor")
kol = ["Model", "Param.\ntop./aktif", "Disk", "tok/s\ntek · 4'lü", "Zor: tam /48\nkapalı → açık", "Zor: test %\nkapalı → açık",
       "SVG\nkapalı → açık", "HTML\nkapalı → açık", "Gerçek iş\nS4 · S5", "Enerji\ntok/kJ"]
xs = [0.05, 0.3, 0.37, 0.43, 0.515, 0.605, 0.69, 0.77, 0.85, 0.93]
for x, b in zip(xs, kol):
    f.text(x, 0.8, b, fontsize=12, color=T2, fontweight="bold", va="top", ha="left" if x == xs[0] else "center")
f.lines.append(plt.Line2D([0.05, 0.97], [0.72, 0.72], transform=f.transFigure, color=GRID, lw=1.5))


def p2(v):
    return f"{v:.2f}" if v is not None else "—"


for i, (e, ad, alt, c, *_) in enumerate(M):
    y = 0.67 - i * 0.095; km = KM[e]; n, h = V[e]["none"], V[e]["high"]; gv = GV[e]
    f.text(xs[0] - 0.002, y, "●", fontsize=16, color=c, va="center")
    f.text(xs[0] + 0.016, y + 0.012, ad, fontsize=15, color=T1, va="center", fontweight="bold")
    f.text(xs[0] + 0.016, y - 0.02, alt, fontsize=10, color=T2, va="center")
    pr = km["param"]
    hucre = [f"{pr['toplam_b']}B / {pr['aktif_b']}B", f"{km['disk_gb']} GB" if km.get("disk_gb") else (f"{DISK[e]:.1f} GB" if e in DISK else "—"),
             f"{B[e]['S1']['tek_tok_s']:.0f} · {B[e]['S1']['dort_toplam_tok_s']:.0f}",
             f"{n['tam']} → {h['tam']}", f"{n['test']:.1f} → {h['test']:.1f}",
             f"{p2(gv[('svg', 'none')])} → {p2(gv[('svg', 'high')])}",
             f"{p2(gv[('html', 'none')])} → {p2(gv[('html', 'high')])}" if gv[("html", "high")] is not None else "görsel girdi yok",
             "{}/{} · {}/{}".format(*hat(e, "S4")[:2], *hat(e, "S5")[:2]) if e in H else "—",
             tr(GUC[e]["tok_kj"]) if GUC[e] else "—"]
    for x, v in zip(xs[1:], hucre):
        f.text(x, y, v, fontsize=13, color=T1, va="center", ha="center")
f.text(0.05, 0.1, "tok/s: 1.500 token uçtan uca · zor: 16 görev, 515 gizli test, 3 deneme, sıcaklık 0.6 · görsel: 0–1 puan (kurallara/hedefe uyum) · "
       "enerji: yonga gücü (CPU+GPU+ANE), görsel test boyunca.\nSwift/Flash-Next enerji bu turda ölçülmedi. Fable-5 GGUF'unda görüntü kodlayıcı yok; "
       "PLE tablosu eksikti, Unsloth'unkiyle birleştirildi.", fontsize=11, color=T2, linespacing=1.5)
f.savefig(OUT / "8_karne.png", facecolor=BG); plt.close(f)

# 7) SVG vitrini: 3 gorev x 5 model, dusunmeli en iyi ornek (izgara.py ile ayni secim kurali)
import shutil
from PIL import Image


def en_iyi(e, gorev):
    ad = [(json.loads((d / "sonuc.json").read_text()).get("puan"), d.name, d) for d in (G / e / gorev).glob("high_*")]
    ad = [x for x in ad if x[0] is not None and (x[2] / "render.png").exists()]
    if not ad:
        return None
    p, n, d = max(ad, key=lambda x: (x[0], x[1]))
    return p, d / "render.png", json.loads((d / "sonuc.json").read_text())["sure_sn"]


SVG = [("01_svg_galata_marti", "Galata önünde\nsimitli martı"), ("02_svg_kapadokya_balon", "Kapadokya\nbalonları"),
       ("03_svg_cay_tavla", "Çay ve tavla")]
HT = [("04_html_giris_formu", "Giriş formu"), ("05_html_fiyat_tablosu", "Fiyat tablosu"), ("06_html_pano_karti", "Enerji\npano kartı")]
HAM = OUT / "cizimler"
HAM.mkdir(exist_ok=True)

f = tuval("Metinden çizim: SVG, 5 model", "Aynı istem, düşünme açık · 3 denemenin en iyisi · altta: puan · süre "
          "(puan = istenen öğeler var mı, güzellik değil)")
w = 0.14; h = w * 16 / 9 * 600 / 800
for k, (e, ad, *_) in enumerate(M):
    f.text(0.15 + k * 0.165 + w / 2, 0.8, ad, fontsize=15, color=RENK[e], fontweight="bold", ha="center")
for i, (g, gad) in enumerate(SVG):
    y0 = 0.58 - i * 0.235
    f.text(0.135, y0 + h / 2, gad, fontsize=14, color=T1, ha="right", va="center")
    for k, (e, *_) in enumerate(M):
        x0 = 0.15 + k * 0.165
        r = en_iyi(e, g)
        if not r:
            continue
        a = f.add_axes([x0, y0, w, h]); a.imshow(Image.open(r[1])); a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_edgecolor(RENK[e]); sp.set_linewidth(2)
        f.text(x0 + w / 2, y0 - 0.012, f"{r[0]:.2f} · {r[2] / 60:.1f} dk", fontsize=11, color=T2, ha="center", va="top")
        shutil.copy(r[1], HAM / f"{g}__{e}.png")
f.savefig(OUT / "5_svg_vitrin.png", facecolor=BG); plt.close(f)

# 8) Ekran goruntusunden HTML: hedef + 4 model (Fable-5 goruntu okuyamiyor)
HM = [x for x in M if x[0] != FB]
f = tuval("Ekran görüntüsünden HTML", "Model görüntüyü okuyup tek dosya HTML+CSS yazıyor · düşünme açık, 3 denemenin en iyisi · "
          "puan: piksel/yapı benzerliği (0–1)\nFable-5 yok: görüntü girdisi almıyor")
w = 0.15; h = w * 16 / 9 * 800 / 1280
for k, (b, c) in enumerate([("Hedef", T1)] + [(ad, RENK[e]) for e, ad, *_ in HM]):
    f.text(0.15 + k * 0.165 + w / 2, 0.76, b, fontsize=15, color=c, fontweight="bold", ha="center")
for i, (g, gad) in enumerate(HT):
    y0 = 0.575 - i * 0.215
    f.text(0.135, y0 + h / 2, gad, fontsize=14, color=T1, ha="right", va="center")
    ims = [(K / "gorsel/gorevler" / g / "hedef.png", None, T3, None)] + [(None, en_iyi(e, g), RENK[e], e) for e, *_ in HM]
    for k, (png, r, c, e) in enumerate(ims):
        x0 = 0.15 + k * 0.165
        png = png or (r[1] if r else None)
        if not png:
            continue
        a = f.add_axes([x0, y0, w, h]); a.imshow(Image.open(png)); a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_edgecolor(c); sp.set_linewidth(2)
        if r:
            f.text(x0 + w / 2, y0 - 0.012, f"{r[0]:.2f} · {r[2] / 60:.1f} dk", fontsize=11, color=T2, ha="center", va="top")
            shutil.copy(r[1], HAM / f"{g}__{e}.png")
        else:
            shutil.copy(png, HAM / f"{g}__hedef.png")
f.savefig(OUT / "6_html_vitrin.png", facecolor=BG); plt.close(f)

print(json.dumps({"zor": {e: {k: {kk: round(vv, 1) for kk, vv in v.items()} for k, v in d.items()} for e, d in V.items()},
                  "inkling_none": {b: {k: round(v, 1) for k, v in d.items()} for b, d in NB.items()},
                  "hat": {e: {k: hat(e, k) for k in ("S4", "S5")} for e in H},
                  "hiz": {e: B[e]["S1"] for e in B}, "guc": {e: (g["ort_w"], g["tok_kj"]) if g else None for e, g in GUC.items()},
                  "gorsel": {e: {f"{t}|{ef}": v for (t, ef), v in d.items()} for e, d in GV.items()}},
                 ensure_ascii=False, indent=0))
