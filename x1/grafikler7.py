"""X paylaşımı 7 — 19 Ara 2026: aynı yerel model + aynı motor, 6 kodlama koşumu (harness) + aynı aileden Pi vs omp.
Veri yalnız harness/ozet.json'dan (x1/harness_ozet.py üretir). Koyu tema, 1600x900 PNG (paylaşım 5-6 ile aynı stil).
Kullanım: rapor-venv/bin/python x1/grafikler7.py   (çıktı: X_CIKTI ya da ~/Desktop/Qwen-X-Paylasim-7)"""
import json
import os
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

KOK = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("X_CIKTI", Path.home() / "Desktop/Qwen-X-Paylasim-7"))
OUT.mkdir(parents=True, exist_ok=True)
BG, T1, T2, T3, GRID = "#191919", "#efefef", "#9c9c9c", "#5f5f5f", "#2e2e2e"
OK, ZA, KAL = "#2a9db0", "#d28e05", "#4a4a4a"          # başarı · doğru ama süre aşımı · kaldı
PI, OMP = "#d28e05", "#2a9db0"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "text.color": T1})
AD = {"omp": "omp", "qwen": "Qwen Code", "hermes": "Hermes", "codex": "Codex", "pi": "Pi", "opencode": "OpenCode"}
DIP = ("Model: Qwen3.8-Flash-Next IQ3_XXS (sabit) · motor: Splash (sabit) · düşünme xhigh · 16 iş × 2 tur · "
       "MacBook Pro M5 Pro 64 GB · tamamen yerel · github.com/gucluceyhan/yerel-llm-kiyas")
K = [k for k in json.loads((KOK / "harness/ozet.json").read_text())["kosular"] if k["kosum"] in AD]


def ozet():
    s = defaultdict(lambda: defaultdict(int))
    for k in K:
        c = s[k["kosum"]]
        c["sure"] += k["sure_sn"]
        if k["sayilmaz"]:
            continue
        za = k["zaman_asimi"]
        c["n"] += 1
        c["ok"] += k["basari"] and not za
        c["za"] += k["basari"] and za
        if k["tip"] == "yeni":
            c["gec"] += k["gecen"] or 0
            c["top"] += k["toplam"] or 0
    return s


def cerceve(baslik, alt):
    fig = plt.figure(figsize=(16, 9), dpi=100, facecolor=BG)
    fig.text(0.05, 0.92, baslik, fontsize=30, weight="bold")
    fig.text(0.05, 0.875, alt, fontsize=15, color=T2)
    fig.text(0.05, 0.03, DIP, fontsize=10.5, color=T3)
    return fig


def eksen(ax):
    ax.set_facecolor(BG)
    for k in ("top", "right", "left"):
        ax.spines[k].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=T2, labelsize=13, length=0)


def g1():
    s = ozet()
    sira = sorted(s, key=lambda h: (s[h]["ok"], s[h]["gec"]))
    fig = cerceve("Aynı model, aynı motor — tek değişken koşum",
                  "Başarılı iş (30 üzerinden; süre aşımı başarı sayılmaz) · sağda gizli testlerden geçen")
    ax = fig.add_axes([0.16, 0.16, 0.62, 0.67]); eksen(ax)
    for i, h in enumerate(sira):
        c = s[h]; kal = c["n"] - c["ok"] - c["za"]
        ax.barh(i, c["ok"], color=OK, height=0.62, edgecolor=BG, linewidth=2)
        ax.barh(i, c["za"], left=c["ok"], color=ZA, height=0.62, edgecolor=BG, linewidth=2)
        ax.barh(i, kal, left=c["ok"] + c["za"], color=KAL, height=0.62, edgecolor=BG, linewidth=2)
        ax.text(c["ok"] - 0.4, i, f'{c["ok"]}/{c["n"]}', ha="right", va="center", fontsize=16, weight="bold", color=BG)
        if c["za"]:
            ax.text(c["ok"] + c["za"] / 2, i, f'+{c["za"]}', ha="center", va="center", fontsize=13, weight="bold", color=BG)
        fig.text(0.80, 0.16 + 0.67 * (i + 0.5) / len(sira), f'{c["gec"]}/{c["top"]}  ·  {c["sure"]/3600:.1f} sa',
                 fontsize=15, va="center", color=T1 if c["gec"] == c["top"] else T2)
    ax.set_yticks(range(len(sira)), [AD[h] for h in sira], fontsize=17, color=T1)
    ax.set_xlim(0, 30); ax.set_ylim(-0.5, len(sira) - 0.5)
    ax.set_xticks([0, 10, 20, 30]); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
    fig.text(0.80, 0.84, "gizli test  ·  toplam süre", fontsize=13, color=T2)
    for j, (r, t) in enumerate([(OK, "başarılı"), (ZA, "doğru ama 60 dk süre aşımı"), (KAL, "kaldı")]):
        x = 0.16 + j * 0.19
        fig.patches.append(plt.Rectangle((x, 0.072), 0.012, 0.02, color=r, transform=fig.transFigure))
        fig.text(x + 0.018, 0.082, t, fontsize=13, va="center", color=T2)
    fig.savefig(OUT / "1_kosum_kiyasi.png", facecolor=BG); plt.close(fig)


def g2():
    isler = defaultdict(dict)
    for k in K:
        if k["kosum"] in ("pi", "omp") and not k["sayilmaz"]:
            isler[k["is"]].setdefault(k["kosum"], []).append(k)
    sira = sorted(isler, key=lambda i: (isler[i]["pi"][0]["tip"] == "yeni", i if i[0] != "U" else f"U{int(i[1:]):02d}"))
    s = ozet()
    fig = cerceve("Aynı aile, aynı motor: Pi ve omp (Pi çatalı)",
                  f'İş başına ortalama süre (2 tur) · ✗ = kaldı, ZA = 60 dk süre aşımı  ·  '
                  f'Pi {s["pi"]["ok"]}/30, omp {s["omp"]["ok"]}/30')
    ax = fig.add_axes([0.13, 0.17, 0.82, 0.66]); eksen(ax)
    for y, i in enumerate(reversed(sira)):
        d = {h: isler[i][h] for h in ("pi", "omp")}
        ort = {h: sum(k["sure_sn"] for k in v) / len(v) / 60 for h, v in d.items()}
        ax.plot([ort["pi"], ort["omp"]], [y, y], color=GRID, lw=3, zorder=1)
        for h, r in (("pi", PI), ("omp", OMP)):
            ax.scatter(ort[h], y, s=150, color=r, zorder=3, edgecolor=BG, linewidth=2)
            iz = "".join(" ZA " if k["zaman_asimi"] else ("✗" if not k["basari"] else "") for k in d[h])
            if iz:
                ax.text(ort[h], y + 0.38, iz, ha="center", fontsize=11, color=r)
    ax.set_yticks(range(len(sira)), list(reversed(sira)), fontsize=13, color=T1)
    ax.set_xlabel("dakika", color=T2, fontsize=13); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.axhline(len([i for i in sira if isler[i]["pi"][0]["tip"] == "yeni"]) - 0.5, color=T3, lw=1, ls=":")
    ax.text(ax.get_xlim()[1], len(sira) - 0.6, "gerçek üretim işleri", ha="right", fontsize=12, color=T2)
    n_yeni = len([i for i in sira if isler[i]["pi"][0]["tip"] == "yeni"])
    ax.text(ax.get_xlim()[1], n_yeni - 1, "sıfırdan web · gömülü C · backend (gizli testli)", ha="right", va="center", fontsize=12, color=T2)
    el = [plt.Line2D([], [], marker="o", ls="", ms=11, color=r, label=t) for r, t in ((PI, "Pi"), (OMP, "omp"))]
    fig.legend(handles=el, loc="lower left", bbox_to_anchor=(0.125, 0.06), ncol=2, frameon=False, fontsize=14, labelcolor=T1)
    fig.savefig(OUT / "2_pi_omp.png", facecolor=BG); plt.close(fig)


SIRA = ["omp", "qwen", "hermes", "codex", "pi", "opencode"]


def g0():
    s = ozet()
    tum = [k for k in json.loads((KOK / "harness/ozet.json").read_text())["kosular"]]
    sa = sum(k["sure_sn"] for k in tum) / 3600
    tok = sum((k["giris_tok"] or 0) + (k["cikis_tok"] or 0) for k in tum) / 1e6
    ist = sum(k["istek"] or 0 for k in tum)
    fig = cerceve("Bir model, altı kodlama aracı", "Koşum (harness) kıyası · 17–19 Aralık 2026 · her şey tek bir Mac'te, yerel")
    kart = [(f"{len(tum)}", "koşu"), (f"{sa:.0f} sa", "toplam koşu süresi"), (f"{tok:.0f} M", "token (giriş + çıkış)"),
            (f"{ist:,}".replace(",", "."), "model isteği"), ("440", "gizli test / koşum"), ("23 → 29", "aynı modelde koşum farkı (/30)")]
    for i, (b, a) in enumerate(kart):
        x, y = 0.05 + (i % 3) * 0.31, 0.55 - (i // 3) * 0.3
        fig.text(x, y, b, fontsize=64, weight="bold", color=OK if i == 5 else T1)
        fig.text(x, y - 0.06, a, fontsize=18, color=T2)
    fig.text(0.05, 0.10, "omp · Qwen Code · Hermes · Codex · Pi · OpenCode  —  model, motor ve işler birebir aynı",
             fontsize=17, color=T2)
    fig.savefig(OUT / "0_kapak.png", facecolor=BG); plt.close(fig)


def g3():
    isler = ["web1", "web2", "gomulu1", "gomulu2", "backend1", "backend2"]
    fig = cerceve("Sıfırdan işler: gizli testlerden geçen",
                  "2 turun toplamı · koşum testleri hiç görmedi · süre aşımında kod yine puanlandı")
    ax = fig.add_axes([0.14, 0.13, 0.80, 0.63]); ax.set_facecolor(BG)
    for sp in ax.spines.values():
        sp.set_visible(False)
    for y, h in enumerate(SIRA):
        for x, i in enumerate(isler):
            ks = [k for k in K if k["kosum"] == h and k["is"] == i]
            g, t = sum(k["gecen"] or 0 for k in ks), sum(k["toplam"] or 0 for k in ks)
            o = g / t
            renk = OK if o == 1 else (ZA if o >= 0.9 else "#b4553f")
            ax.add_patch(plt.Rectangle((x + 0.04, y + 0.06), 0.92, 0.88, color=renk, alpha=0.35 + 0.65 * (1 if o == 1 else 1 - o + 0.3)))
            ax.text(x + 0.5, y + 0.42, f"{g}/{t}", ha="center", va="center", fontsize=17, weight="bold", color=T1)
            za = sum(k["zaman_asimi"] for k in ks)
            if za:
                ax.text(x + 0.5, y + 0.74, f"{za}× süre aşımı", ha="center", va="center", fontsize=10.5, color=T1)
    ax.set_xlim(0, len(isler)); ax.set_ylim(len(SIRA), 0)
    ax.set_xticks([x + 0.5 for x in range(len(isler))], ["web1\nkonferans", "web2\ne-ticaret", "gömülü1\nModbus RTU",
                  "gömülü2\nhalka tampon", "backend1\nREST", "backend2\nrezervasyon"], fontsize=13, color=T1)
    ax.set_yticks([y + 0.5 for y in range(len(SIRA))], [AD[h] for h in SIRA], fontsize=16, color=T1)
    ax.tick_params(length=0); ax.xaxis.tick_top()
    for j, (r, t) in enumerate([(OK, "hepsi geçti"), (ZA, "%90+"), ("#b4553f", "%90 altı")]):
        fig.patches.append(plt.Rectangle((0.14 + j * 0.14, 0.072), 0.012, 0.02, color=r, transform=fig.transFigure))
        fig.text(0.14 + j * 0.14 + 0.018, 0.082, t, fontsize=13, va="center", color=T2)
    fig.savefig(OUT / "3_gizli_test_haritasi.png", facecolor=BG); plt.close(fig)


NEDEN = [("sure_asimi", "60 dk süre aşımı", ZA), ("gizli_test_eksik", "gizli test eksik", "#b4553f"),
         ("bos_birakti", "kod yazmadan bitirdi", "#8a6fd1"), ("lint", "lint (ruff) kırmızı", "#5b8def"),
         ("test_kirmizi", "test kırmızı", "#c75b8a")]


def g4():
    fig = cerceve("Neden kaldılar?", "Başarısız ya da süreyi aşan her koşunun sınıfı (30 koşu üzerinden)")
    ax = fig.add_axes([0.16, 0.16, 0.62, 0.67]); eksen(ax)
    sira = list(reversed(SIRA))
    for y, h in enumerate(sira):
        x = 0
        for kod, ad, r in NEDEN:
            n = sum(1 for k in K if k["kosum"] == h and k["neden"] == kod and not k["sayilmaz"])
            if n:
                ax.barh(y, n, left=x, color=r, height=0.62, edgecolor=BG, linewidth=2)
                ax.text(x + n / 2, y, str(n), ha="center", va="center", fontsize=15, weight="bold", color=BG)
                x += n
        if x == 1 and h == "omp":
            ax.text(x + 0.15, y, "kod doğru, yalnız süre aştı", va="center", fontsize=13, color=T2)
        if x == 0:
            ax.text(0.1, y, "—", va="center", color=T2)
    ax.set_yticks(range(len(sira)), [AD[h] for h in sira], fontsize=17, color=T1)
    ax.set_xlim(0, 8); ax.set_xticks(range(0, 9, 2)); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
    for j, (_, t, r) in enumerate(NEDEN):
        yy = 0.80 - j * 0.07
        fig.patches.append(plt.Rectangle((0.80, yy - 0.01), 0.012, 0.02, color=r, transform=fig.transFigure))
        fig.text(0.818, yy, t, fontsize=14, va="center", color=T1)
    fig.savefig(OUT / "4_kalma_nedenleri.png", facecolor=BG); plt.close(fig)


def kucuk_coklu(dosya, baslik, alt, paneller):
    """paneller: [(panel başlığı, {kosum: değer}, biçim)] — ortak eksen yok, her panel kendi ölçeğinde (çift eksen yok)."""
    fig = cerceve(baslik, alt)
    w = 0.86 / len(paneller)
    for j, (pb, v, bic) in enumerate(paneller):
        ax = fig.add_axes([0.12 + j * w + (0.03 if j else 0), 0.13, w - 0.06, 0.66]); eksen(ax)
        sira = list(reversed(SIRA))
        enk = min(v.values())
        for y, h in enumerate(sira):
            ax.barh(y, v[h], color=OK if v[h] == enk else "#3a5f66", height=0.6)
            ax.text(v[h], y, " " + bic.format(v[h]), va="center", fontsize=13, color=T1)
        ax.set_xlim(0, max(v.values()) * 1.35); ax.set_xticks([])
        ax.set_yticks(range(len(sira)), [AD[h] for h in sira] if j == 0 else [""] * len(sira), fontsize=15, color=T1)
        ax.set_title(pb, fontsize=15, color=T2, loc="left", pad=12)
    fig.savefig(OUT / dosya, facecolor=BG); plt.close(fig)


def ort(h, alan, tip=None, bol=1, sayilmaz_dahil=True):
    ks = [k for k in K if k["kosum"] == h and (tip is None or k["tip"] == tip) and (sayilmaz_dahil or not k["sayilmaz"])]
    return sum(k[alan] or 0 for k in ks) / len(ks) / bol


def g5():
    kucuk_coklu("5_token_ekonomisi.png", "Aynı iş için ne kadar konuştular?",
                "Koşu başına ortalama (32 koşu) · ölçüm vekilinden, koşumun kendi raporundan değil · en düşük vurgulu",
                [("model isteği / koşu", {h: ort(h, "istek") for h in SIRA}, "{:.0f}"),
                 ("giriş token / koşu", {h: ort(h, "giris_tok", bol=1e6) for h in SIRA}, "{:.2f} M"),
                 ("çıkış token / koşu", {h: ort(h, "cikis_tok", bol=1e3) for h in SIRA}, "{:.0f} K")])


def g6():
    kucuk_coklu("6_sure_profili.png", "Kısa işte hızlı olan, uzun işte hızlı değil",
                "Koşu başına ortalama süre (dakika) · süre aşımı 60 dk sayıldı · U9 hariç · en kısa vurgulu",
                [("gerçek üretim işleri (dar)", {h: ort(h, "sure_sn", "uretim", 60, False) for h in SIRA}, "{:.1f} dk"),
                 ("sıfırdan işler (uzun)", {h: ort(h, "sure_sn", "yeni", 60) for h in SIRA}, "{:.1f} dk")])


def g7():
    fig = cerceve("Aynı iş, ikinci kez: tutarlılık", "Tur 1 ve tur 2'de başarılı iş sayısı (15 iş/tur) · iki turda da geçen iş sayısı sağda")
    ax = fig.add_axes([0.16, 0.14, 0.62, 0.68]); eksen(ax)
    sira = list(reversed(SIRA))
    for y, h in enumerate(sira):
        t = {}
        for tur in (1, 2):
            t[tur] = sum(1 for k in K if k["kosum"] == h and k["tur"] == tur and k["basari"] and not k["zaman_asimi"] and not k["sayilmaz"])
        ax.plot([t[1], t[2]], [y + 0.14, y - 0.14], color=GRID, lw=3, zorder=1)
        ax.scatter(t[1], y + 0.14, s=170, color=PI, zorder=3, edgecolor=BG, linewidth=2)
        ax.scatter(t[2], y - 0.14, s=170, color=OMP, zorder=3, edgecolor=BG, linewidth=2, marker="D")
        isler = {k["is"] for k in K if k["kosum"] == h and not k["sayilmaz"]}
        iki = sum(1 for i in isler if all(k["basari"] and not k["zaman_asimi"] for k in K if k["kosum"] == h and k["is"] == i))
        fig.text(0.80, 0.14 + 0.68 * (y + 0.5) / len(sira), f"{iki}/15 iş iki turda da", fontsize=15, va="center",
                 color=T1 if iki >= 14 else T2)
    ax.set_yticks(range(len(sira)), [AD[h] for h in sira], fontsize=17, color=T1)
    ax.set_ylim(-0.5, len(sira) - 0.5)
    ax.set_xlim(9.5, 15.5); ax.set_xticks(range(10, 16)); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
    el = [plt.Line2D([], [], marker="o", ls="", ms=11, color=PI, label="tur 1"),
          plt.Line2D([], [], marker="D", ls="", ms=10, color=OMP, label="tur 2")]
    fig.legend(handles=el, loc="lower left", bbox_to_anchor=(0.155, 0.04), ncol=2, frameon=False, fontsize=14, labelcolor=T1)
    fig.savefig(OUT / "7_tutarlilik.png", facecolor=BG); plt.close(fig)


if __name__ == "__main__":
    g0(); g1(); g2(); g3(); g4(); g5(); g6(); g7(); print(OUT)
