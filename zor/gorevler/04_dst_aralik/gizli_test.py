import random

import pytest

from cozum import birlestir, toplam_sure

BER = "Europe/Berlin"
NY = "America/New_York"
IST = "Europe/Istanbul"


def test_ornek_istanbul():
    assert birlestir([("2026-06-01T10:00", "2026-06-01T12:00"),
                      ("2026-06-01T11:00", "2026-06-01T13:00")], IST) == [
        ("2026-06-01T07:00:00Z", "2026-06-01T10:00:00Z")]


def test_ilkbahar_gecisi_bes_saat():
    assert toplam_sure([("2026-03-29T00:00", "2026-03-29T06:00")], BER) == 5 * 3600
    assert birlestir([("2026-03-29T00:00", "2026-03-29T06:00")], BER) == [
        ("2026-03-28T23:00:00Z", "2026-03-29T04:00:00Z")]


def test_olmayan_saat_baslangic():
    with pytest.raises(ValueError):
        birlestir([("2026-03-29T02:30", "2026-03-29T04:00")], BER)


def test_olmayan_saat_bitis():
    with pytest.raises(ValueError):
        birlestir([("2026-03-29T01:00", "2026-03-29T02:00")], BER)


def test_olmayan_saat_new_york():
    with pytest.raises(ValueError):
        toplam_sure([("2026-03-08T02:15", "2026-03-08T05:00")], NY)


def test_gecis_siniri_gecerli():
    # 03:00 Berlin'de 29 Mart'ta vardır
    assert toplam_sure([("2026-03-29T01:59", "2026-03-29T03:00")], BER) == 60


def test_sonbahar_ayni_yerel_saat_bir_saat():
    assert birlestir([("2026-10-25T02:30", "2026-10-25T02:30")], BER) == [
        ("2026-10-25T00:30:00Z", "2026-10-25T01:30:00Z")]


def test_sonbahar_genis_yorum():
    assert toplam_sure([("2026-10-25T02:00", "2026-10-25T03:00")], BER) == 2 * 3600


def test_sonbahar_gun_25_saat():
    assert toplam_sure([("2026-10-25T00:00", "2026-10-26T00:00")], BER) == 25 * 3600


def test_yerelde_geri_giden_ama_gecerli():
    assert birlestir([("2026-10-25T02:40", "2026-10-25T02:20")], BER) == [
        ("2026-10-25T00:40:00Z", "2026-10-25T01:20:00Z")]


def test_gercekten_ters_aralik():
    with pytest.raises(ValueError):
        birlestir([("2026-06-01T12:00", "2026-06-01T11:00")], BER)


def test_bos_aralik_atilir():
    assert birlestir([("2026-06-01T12:00", "2026-06-01T12:00")], BER) == []
    assert toplam_sure([("2026-06-01T12:00", "2026-06-01T12:00")], BER) == 0


def test_bos_girdi():
    assert birlestir([], BER) == []
    assert toplam_sure([], BER) == 0


def test_uc_uca_degen_birlesir():
    assert birlestir([("2026-01-05T10:00", "2026-01-05T11:00"),
                      ("2026-01-05T11:00", "2026-01-05T12:00")], BER) == [
        ("2026-01-05T09:00:00Z", "2026-01-05T11:00:00Z")]


def test_saniyeli_ve_sirasiz():
    sonuc = birlestir([("2026-01-05T15:00:30", "2026-01-05T16:00"),
                       ("2026-01-05T10:00", "2026-01-05T10:00:01")], IST)
    assert sonuc == [("2026-01-05T07:00:00Z", "2026-01-05T07:00:01Z"),
                     ("2026-01-05T12:00:30Z", "2026-01-05T13:00:00Z")]


def test_icerilen_aralik():
    assert toplam_sure([("2026-01-05T08:00", "2026-01-05T18:00"),
                        ("2026-01-05T09:00", "2026-01-05T10:00")], NY) == 10 * 3600


def test_dst_ustunden_birlestirme_new_york():
    # 1 Kasım 2026 01:30 iki kez yaşanır; ilk aralık bitişi (ikinci yaşanış) ile ikinci aralık değmeli
    sonuc = birlestir([("2026-11-01T00:30", "2026-11-01T01:30"),
                       ("2026-11-01T01:45", "2026-11-01T03:00")], NY)
    # ilk: 04:30Z - 06:30Z ; ikinci: başlangıç ilk yaşanış 01:45 EDT = 05:45Z, bitiş 08:00Z
    assert sonuc == [("2026-11-01T04:30:00Z", "2026-11-01T08:00:00Z")]


def test_ofsetli_girdi_reddedilir():
    with pytest.raises(ValueError):
        birlestir([("2026-01-05T10:00+02:00", "2026-01-05T11:00")], BER)


def test_okunamayan_metin():
    with pytest.raises(ValueError):
        birlestir([("dün", "bugün")], BER)


def test_bilinmeyen_saat_dilimi():
    with pytest.raises(ValueError):
        birlestir([("2026-01-05T10:00", "2026-01-05T11:00")], "Mars/Olympus_Mons")


def test_buyuk_girdi():
    rnd = random.Random(42)
    araliklar = []
    for _ in range(20000):
        gun = rnd.randint(1, 28)
        ay = rnd.choice([1, 2, 5, 7, 11, 12])
        s = rnd.randint(0, 20)
        araliklar.append((f"2026-{ay:02d}-{gun:02d}T{s:02d}:00", f"2026-{ay:02d}-{gun:02d}T{s + 2:02d}:30"))
    sonuc = birlestir(araliklar, IST)
    for (a, b), (c, d) in zip(sonuc, sonuc[1:]):
        assert b < c
    assert toplam_sure(araliklar, IST) > 0
