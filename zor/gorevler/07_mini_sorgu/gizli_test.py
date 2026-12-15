import copy
import random

import pytest

from cozum import SorguHatasi, sorgula

SATIRLAR = [
    {"id": 1, "ad": "Ayşe", "sehir": "İzmir", "yas": 34, "puan": 88.5, "aktif": True},
    {"id": 2, "ad": "Bora", "sehir": "Ankara", "yas": None, "puan": 72, "aktif": False},
    {"id": 3, "ad": "Cem", "sehir": "İzmir", "yas": 29, "aktif": True},
    {"id": 4, "ad": "Deniz", "sehir": None, "yas": 41, "puan": 95, "aktif": True},
    {"id": 5, "ad": "Ece", "sehir": "Bursa", "yas": "bilinmiyor", "puan": 60, "aktif": False},
    {"id": 6, "ad": "O'Neil", "sehir": "Ankara", "yas": 29, "puan": 72, "aktif": True},
]


def ids(q):
    return [r["id"] for r in sorgula(SATIRLAR, q)]


def test_select_yildiz_kopya():
    s = sorgula(SATIRLAR, "SELECT *")
    assert s == SATIRLAR
    assert all(a is not b for a, b in zip(s, SATIRLAR))


def test_ornek():
    satirlar = [{"ad": "Ayşe", "yas": 34}, {"ad": "Bora", "yas": None}, {"ad": "Cem", "yas": 29}]
    assert sorgula(satirlar, "SELECT ad WHERE NOT (yas > 30) ORDER BY ad DESC") == [{"ad": "Cem"}]


def test_null_ve_farkli_tur_bilinmiyor():
    assert ids("SELECT id WHERE yas > 30") == [1, 4]


def test_not_bilinmiyor():
    assert ids("SELECT id WHERE NOT (yas > 30)") == [3, 6]


def test_esit_degil_null():
    assert ids("SELECT id WHERE sehir != 'İzmir'") == [2, 5, 6]
    assert ids("SELECT id WHERE sehir <> 'İzmir'") == [2, 5, 6]


def test_is_null():
    assert ids("SELECT id WHERE sehir IS NULL") == [4]
    assert ids("SELECT id WHERE sehir IS NOT NULL") == [1, 2, 3, 5, 6]


def test_eksik_alan_null():
    assert ids("SELECT id WHERE puan IS NULL") == [3]


def test_null_esitlik_hep_bilinmiyor():
    assert ids("SELECT id WHERE yas = NULL") == []
    assert ids("SELECT id WHERE NOT (yas = NULL)") == []


def test_in():
    assert ids("SELECT id WHERE yas IN (29, 41)") == [3, 4, 6]


def test_not_in_null_tuzagi():
    assert ids("SELECT id WHERE yas NOT IN (29, NULL)") == []


def test_not_in_farkli_tur():
    assert ids("SELECT id WHERE yas NOT IN (29)") == [1, 4, 5]


def test_in_bool():
    assert ids("SELECT id WHERE aktif IN (TRUE)") == [1, 3, 4, 6]
    assert ids("SELECT id WHERE aktif IN (1)") == []


def test_bool_sayi_karsilastirma():
    assert ids("SELECT id WHERE aktif = 1") == []
    assert ids("SELECT id WHERE NOT (aktif = 1)") == []


def test_kacisli_metin():
    assert ids("SELECT id WHERE ad = 'O''Neil'") == [6]


def test_metin_icinde_anahtar_sozcuk():
    assert ids("SELECT id WHERE ad = 'select or and where'") == []


def test_kucuk_harf_anahtar_sozcukler():
    assert ids("select id where aktif = true order by id desc") == [6, 4, 3, 1]


def test_alan_adi_harf_duyarli():
    assert sorgula(SATIRLAR, "SELECT Ad WHERE id = 1") == [{"Ad": None}]


def test_or_bilinmiyor():
    assert ids("SELECT id WHERE yas > 30 OR aktif = TRUE") == [1, 3, 4, 6]


def test_and_onceligi():
    assert ids("SELECT id WHERE sehir = 'Ankara' OR sehir = 'İzmir' AND yas > 30") == [1, 2, 6]
    assert ids("SELECT id WHERE (sehir = 'Ankara' OR sehir = 'İzmir') AND yas > 30") == [1]


def test_iki_alan_karsilastirma():
    assert ids("SELECT id WHERE puan > yas") == [1, 4, 6]


def test_sabit_solda():
    assert ids("SELECT id WHERE 30 < yas") == [1, 4]


def test_int_float_esit():
    assert ids("SELECT id WHERE puan = 72.0") == [2, 6]
    assert ids("SELECT id WHERE puan >= -1 AND puan < 70") == [5]


def test_order_karisik_turler_asc():
    assert ids("SELECT id ORDER BY yas") == [3, 6, 1, 4, 5, 2]


def test_order_karisik_turler_desc():
    assert ids("SELECT id ORDER BY yas DESC") == [2, 5, 4, 1, 3, 6]


def test_order_cok_anahtar():
    assert ids("SELECT id ORDER BY sehir DESC, puan ASC") == [4, 1, 3, 5, 2, 6]


def test_order_bool():
    assert ids("SELECT id ORDER BY aktif, id DESC") == [5, 2, 6, 4, 3, 1]


def test_limit_offset():
    assert ids("SELECT id ORDER BY id LIMIT 2 OFFSET 1") == [2, 3]
    assert ids("SELECT id LIMIT 0") == []
    assert ids("SELECT id LIMIT 3 OFFSET 10") == []
    assert ids("SELECT id ORDER BY id DESC LIMIT 2") == [6, 5]


def test_projeksiyon_sira_ve_eksik():
    s = sorgula(SATIRLAR, "SELECT puan, ad WHERE id = 3")
    assert s == [{"puan": None, "ad": "Cem"}]
    assert list(s[0].keys()) == ["puan", "ad"]


def test_secilmeyen_alana_gore_sirala():
    assert sorgula(SATIRLAR, "SELECT ad ORDER BY puan DESC LIMIT 2") == [{"ad": "Cem"}, {"ad": "Deniz"}]


def test_girdi_degismez():
    once = copy.deepcopy(SATIRLAR)
    sorgula(SATIRLAR, "SELECT * WHERE aktif = TRUE ORDER BY ad DESC LIMIT 2")
    sorgula(SATIRLAR, "SELECT ad ORDER BY yas")
    assert SATIRLAR == once


@pytest.mark.parametrize("q", [
    "", "SELECT", "SELECT id,", "SELECT id WHERE", "SELECT id WHERE ad = 'x",
    "SELECT id LIMIT -1", "SELECT id LIMIT 1.5", "SELECT id ORDER id", "SELECT id ad",
    "SELECT id, id", "FROM x", "SELECT id WHERE (ad = 'x'", "SELECT id OFFSET 2",
    "SELECT id WHERE ad == 'x'", "SELECT id WHERE ad IN ()", "SELECT id WHERE ad IS 'x'",
    "SELECT id LIMIT 1 WHERE id = 1", "SELECT select", "SELECT id WHERE id = 1 extra",
    "SELECT id ORDER BY id DESC ASC",
])
def test_hatalar(q):
    with pytest.raises(SorguHatasi):
        sorgula(SATIRLAR, q)


def test_buyuk_veri():
    rnd = random.Random(7)
    rows = []
    for i in range(60000):
        rows.append({"id": i, "k": rnd.choice([None, 1, 2, 3, "x"]), "v": rnd.randint(0, 1000)})
    s = sorgula(rows, "SELECT id, v WHERE k IN (1, 2) AND v >= 500 ORDER BY v DESC, id LIMIT 100")
    beklenen = sorted([r for r in rows if r["k"] in (1, 2) and not isinstance(r["k"], bool) and r["v"] >= 500],
                      key=lambda r: (-r["v"], r["id"]))[:100]
    assert s == [{"id": r["id"], "v": r["v"]} for r in beklenen]
