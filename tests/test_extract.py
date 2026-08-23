import pytest

from sut_kg import config
from sut_kg.extract import metni_cikar, tirelemeleri_birlestir


def test_tireleme_kucuk_harfler_arasinda_birlestirilir():
    assert tirelemeleri_birlestir("sag-\nlik hizmeti") == "saglik hizmeti"


def test_tireleme_buyuk_harf_oncesinde_birlestirilmez():
    metin = "Degisik:RG-\n9/5/2024"
    assert tirelemeleri_birlestir(metin) == metin


def test_madde_ayraci_olan_tire_korunur():
    metin = "4.2.6.A -\nBuyume"
    assert tirelemeleri_birlestir(metin) == metin


@pytest.mark.yavas
def test_gercek_pdf_metni_ve_sayfa_haritasi():
    metin, satir_sayfa = metni_cikar(config.HAM_PDF)
    satirlar = metin.split("\n")
    assert len(satirlar) == len(satir_sayfa)
    assert satir_sayfa[0] == 1
    assert max(satir_sayfa) == 257
    assert "SOSYAL GÜVENLİK KURUMU SAĞLIK UYGULAMA TEBLİĞİ" in metin
    assert "Büyüme hormonu bozuklukları" in metin
    # 4.2.6.A dogru sayfaya haritalanmali
    idx = next(i for i, s in enumerate(satirlar) if s.strip().startswith("4.2.6.A -"))
    assert 1 <= satir_sayfa[idx] <= 257
