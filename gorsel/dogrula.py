"""Puanlayici dogrulamasi (MODEL CAGIRMAZ): dogrula/ornekler/<gorev>/{iyi,kotu}.md yanitlarini
gorsel_kos.py ile ayni yoldan (ortak.puanla) puanlar; ayrica bos yanit (blok yok) tabanini olcer.
Ciktilar sonuc/_dogrula_iyi|_dogrula_kotu/<gorev>/none_1/ altina yazilir (izgara.py ile de denenebilir).
Kullanim: rapor-venv/bin/python dogrula.py   -> her gorevde iyi > kotu > =bos degilse cikis kodu 1
"""
import json, sys
import ortak

ORN = ortak.G / "dogrula" / "ornekler"
hata = 0
print(f"{'gorev':26} {'iyi':>7} {'kotu':>7} {'bos':>5} {'bosblok':>7}  render(iyi/kotu)  ayrinti")
for g in ortak.gorev_listesi():
    p = {}
    for tur in ("iyi", "kotu"):
        d = ortak.SONUC / f"_dogrula_{tur}" / g.name / "none_1"
        metin = (ORN / g.name / f"{tur}.md").read_text(encoding="utf-8")
        d.mkdir(parents=True, exist_ok=True)
        (d / "yanit.md").write_text(metin, encoding="utf-8")
        r = {"gorev": g.name, "efor": "none", "i": 1, **ortak.puanla(g, metin, d)}
        (d / "sonuc.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
        p[tur] = r
    bos = ortak.puanla(g, "Üzgünüm, çizemiyorum.", ortak.SONUC / "_dogrula_bos" / g.name)
    # bilgi amacli taban: blok var ama icerik bos (svg: bos <svg>, html: bos beyaz sayfa)
    bos_blok = {"svg": '```svg\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600"></svg>\n```',
                "html": "```html\n<!DOCTYPE html><html><body></body></html>\n```"}[p["iyi"]["tur"]]
    beyaz = ortak.puanla(g, bos_blok, ortak.SONUC / "_dogrula_bos" / g.name / "bos_blok")
    ri, rk = (ortak.SONUC / f"_dogrula_{t}" / g.name / "none_1" / "render.png" for t in ("iyi", "kotu"))
    if p["iyi"]["tur"] == "svg":
        ay = (f"xml {p['iyi']['xml_gecerli']}/{p['kotu']['xml_gecerli']} oge {p['iyi']['oge_orani']}/{p['kotu']['oge_orani']} "
              f"render {p['iyi']['render_puani']}/{p['kotu']['render_puani']}")
    else:
        ay = f"iyi {p['iyi']['bilesenler']} konsol {p['iyi']['konsol_hata_sayisi']} | kotu {p['kotu']['bilesenler']} konsol {p['kotu']['konsol_hata_sayisi']}"
    ok = p["iyi"]["puan"] > p["kotu"]["puan"] >= bos["puan"] and ri.exists()
    hata += not ok
    print(f"{g.name:26} {p['iyi']['puan']:7.4f} {p['kotu']['puan']:7.4f} {bos['puan']:5.2f} {beyaz['puan']:7.4f}  "
          f"{ri.exists()!s:5}/{rk.exists()!s:5}  {'OK ' if ok else 'HATA'} {ay}")
print("SONUC:", "TUM GOREVLERDE iyi > kotu" if not hata else f"{hata} gorevde siralama BOZUK")
sys.exit(1 if hata else 0)
