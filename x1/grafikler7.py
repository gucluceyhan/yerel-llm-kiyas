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


if __name__ == "__main__":
    g1(); g2(); print(OUT)
