"""Görev setini doğrular: referans ve naif çözümleri gizli testlere karşı koşar.

Kullanım:
  python3 dogrula.py                      # tüm görevler, referans + naif
  python3 dogrula.py --cozum-dizini DIR   # DIR/<NN_ad>/cozum.py dosyalarını (ör. bir modelin çıktıları) koşar
"""
import argparse
import pathlib
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from functools import lru_cache

KOK = pathlib.Path(__file__).resolve().parent
GOREVLER = KOK / "gorevler"


@lru_cache(maxsize=None)
def toplam_say(gorev: pathlib.Path) -> int:
    """Görevin test sayısı: referans çözümle toplanır (aday çözüm çökse bile payda sabit kalsın)."""
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        shutil.copy(gorev / "gizli_test.py", d / "gizli_test.py")
        shutil.copy(gorev / "referans.py", d / "cozum.py")
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--collect-only",
                            "gizli_test.py"], cwd=d, capture_output=True, text=True, timeout=300)
        return sum(1 for satir in p.stdout.splitlines() if "::" in satir)


def kos(gorev: pathlib.Path, cozum: pathlib.Path) -> dict:
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        shutil.copy(gorev / "gizli_test.py", d / "gizli_test.py")
        shutil.copy(KOK / "conftest.py", d / "conftest.py")
        shutil.copy(cozum, d / "cozum.py")
        xml = d / "sonuc.xml"
        try:
            p = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line",
                 f"--junitxml={xml}", "gizli_test.py"],
                cwd=d, capture_output=True, text=True, timeout=900,
            )
            cikti = p.stdout[-3000:] + p.stderr[-2000:]
        except subprocess.TimeoutExpired:
            return {"gecen": 0, "toplam": toplam_say(gorev), "ozet": "TOPLAM ZAMAN ASIMI"}
        ozet = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ""
        toplam = toplam_say(gorev)
        gecen = 0
        if xml.exists():
            kok = ET.parse(xml).getroot()
            for tc in kok.iter("testcase"):
                if not any(c.tag in ("failure", "error", "skipped") for c in tc):
                    gecen += 1
        return {"gecen": gecen, "toplam": toplam, "ozet": ozet, "cikti": cikti}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cozum-dizini")
    ap.add_argument("gorev", nargs="*")
    a = ap.parse_args()
    gorevler = sorted(p for p in GOREVLER.iterdir() if p.is_dir())
    if a.gorev:
        gorevler = [g for g in gorevler if any(g.name.startswith(x) for x in a.gorev)]
    for g in gorevler:
        if a.cozum_dizini:
            c = pathlib.Path(a.cozum_dizini) / g.name / "cozum.py"
            r = kos(g, c) if c.exists() else {"gecen": 0, "toplam": toplam_say(g), "ozet": "cozum.py yok"}
            print(f"{g.name:28s} {r['gecen']}/{r['toplam']}  | {r['ozet']}")
        else:
            r1 = kos(g, g / "referans.py")
            r2 = kos(g, g / "naif.py")
            print(f"{g.name:28s} referans {r1['gecen']}/{r1['toplam']}  naif {r2['gecen']}/{r2['toplam']}")
            print(f"    ref : {r1['ozet']}")
            print(f"    naif: {r2['ozet']}")


if __name__ == "__main__":
    main()
