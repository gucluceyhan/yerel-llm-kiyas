"""html gorevlerinin hedef.html dosyalarindan hedef.png (HTML_GENISLIKxHTML_YUKSEKLIK) uretir.
Kullanim: rapor-venv/bin/python hedef_uret.py
"""
import json
import ortak

for g in ortak.gorev_listesi():
    if json.loads((g / "meta.json").read_text())["tur"] != "html":
        continue
    r = ortak.render((g / "hedef.html").read_text(encoding="utf-8"), ortak.HTML_GEN, ortak.HTML_YUK, g / "hedef.png")
    print(g.name, "hedef.png", "konsol_hata:", len(r["konsol_hatalari"]), "engellenen:", len(r["engellenen_istekler"]))
