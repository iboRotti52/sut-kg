import pytest

from sut_kg import numara


@pytest.mark.parametrize(
    "no, beklenen",
    [
        ("4", ["4"]),
        ("4.2", ["4", "2"]),
        ("4.2.6.A", ["4", "2", "6", "A"]),
        ("4.2.6.A-1", ["4", "2", "6", "A", "1"]),
        ("2.4.4.İ-1-3", ["2", "4", "4", "İ", "1", "3"]),
    ],
)
def test_bilesenler(no, beklenen):
    assert numara.bilesenler(no) == beklenen


@pytest.mark.parametrize(
    "no, beklenen",
    [("4", 1), ("4.2", 2), ("4.2.6.A", 4), ("4.2.6.A-1", 5), ("2.4.4.İ-1-3", 6)],
)
def test_seviye(no, beklenen):
    assert numara.seviye(no) == beklenen


@pytest.mark.parametrize(
    "no, beklenen",
    [
        ("4", None),
        ("4.2", "4"),
        ("4.2.6", "4.2"),
        ("4.2.6.A", "4.2.6"),
        ("4.2.6.A-1", "4.2.6.A"),
        ("2.4.4.İ-1-3", "2.4.4.İ-1"),
        ("2.4.4.İ.1-4", "2.4.4.İ.1"),
    ],
)
def test_ust_madde_no(no, beklenen):
    assert numara.ust_madde_no(no) == beklenen


def test_atalar_kokten_uzaga_siralanir():
    assert numara.atalar("4.2.6.A-1") == ["4.2.6.A", "4.2.6", "4.2", "4"]


def test_kokun_atasi_yoktur():
    assert numara.atalar("4") == []


def test_makul_ilk_cocuk_kabul_edilir():
    assert numara.cocugu_mu("4.2.6.A-1", "4.2.6.A")
    assert numara.cocugu_mu("4.2.6.A", "4.2.6")
    assert numara.cocugu_mu("1.1", "1")
    assert numara.cocugu_mu("2.4.3-A", "2.4.3")


def test_makul_olmayan_ilk_cocuk_reddedilir():
    # binlik ayrac: "3.500" hicbir sekilde 3'un ilk cocugu olamaz
    assert not numara.cocugu_mu("3.500", "3")


def test_ardil_sayisal_ve_harfli():
    assert numara.ardili_mi("4.2.6.A-2", "4.2.6.A-1")
    assert numara.ardili_mi("4.2.6.B", "4.2.6.A")
    assert numara.ardili_mi("2.4.4.Ö", "2.4.4.O")


def test_ardil_geriye_gidemez():
    assert not numara.ardili_mi("1.8.3", "1.8.4")


def test_ardil_mesafesi_ucten_buyuk_olamaz():
    assert not numara.ardili_mi("3.500", "3.2")


def test_ata_ardili_kabul_edilir():
    assert numara.gecerli_baslik_mi("4.2.6.B", "4.2.6.A-5")
    assert numara.gecerli_baslik_mi("4.2.7", "4.2.6.B-3")
    assert numara.gecerli_baslik_mi("1.4.2", "1.4.1.B")


def test_bolum_gecisi_adayin_atasi_uzerinden_kabul_edilir():
    # "2" hicbir zaman baslik olarak yazilmaz; 2.1'in atasi olarak dogrulanir
    assert numara.gecerli_baslik_mi("2.1", "1.11")
    assert numara.gecerli_baslik_mi("4.1", "3.3.33.D")


def test_tek_seviyeli_aday_reddedilir():
    assert not numara.gecerli_baslik_mi("2", "1.4.1")


def test_binlik_ayrac_ata_uzerinden_de_kabul_edilmez():
    # atasi "3", "2.x"in atasi "2"nin ardili olsa bile zincir kontrolu eler
    assert not numara.gecerli_baslik_mi("3.500", "2.6.1.B-4")
    assert not numara.gecerli_baslik_mi("2.000", "1.11")


def test_geriye_capraz_referans_reddedilir():
    assert not numara.gecerli_baslik_mi("1.8.3", "1.8.4")


def test_ayrac_varyantlari_tum_kombinasyonlari_uretir():
    assert set(numara.ayrac_varyantlari("4.2.6")) == {"4.2.6", "4-2.6", "4.2-6", "4-2-6"}


def test_belgedeki_yazim_hatasi_en_az_degisiklikle_duzeltilir():
    # Resmi belgede "2.4.4.İ.1-4" yaziyor; dizi 2.4.4.İ-1-1/-2/-3 diye gidiyor.
    # Iki varyant gecerli ("2.4.4.İ-1.4" ve "2.4.4.İ-1-4"); tek ayrac degisikligi
    # gerektiren dogru olani secilmeli.
    assert numara.duzelt("2.4.4.İ.1-4", "2.4.4.İ-1-3") == "2.4.4.İ-1-4"


def test_duzeltilemeyen_aday_none_doner():
    assert numara.duzelt("3.500", "3.2.1") is None


def test_siralama_anahtari_sayisal_sirayi_korur():
    numaralar = ["4.2.10", "4.2.9", "4.2.1"]
    assert sorted(numaralar, key=numara.siralama_anahtari) == ["4.2.1", "4.2.9", "4.2.10"]


def test_siralama_anahtari_harfleri_turk_alfabesine_gore_sirala():
    numaralar = ["2.4.4.Ö", "2.4.4.O", "2.4.4.C", "2.4.4.Ç"]
    assert sorted(numaralar, key=numara.siralama_anahtari) == [
        "2.4.4.C", "2.4.4.Ç", "2.4.4.O", "2.4.4.Ö",
    ]


def test_siralama_anahtari_ust_madde_once_gelir():
    numaralar = ["4.2.6.A-1", "4.2.6", "4.2.6.A"]
    assert sorted(numaralar, key=numara.siralama_anahtari) == [
        "4.2.6", "4.2.6.A", "4.2.6.A-1",
    ]
