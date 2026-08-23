import pytest

from sut_kg import config
from sut_kg.parse import maddeleri_ayristir, on_eleme

ORNEK = """4.2.6 - Büyüme bozuklukları
4.2.6.A - Büyüme hormonu bozuklukları
(1) Hastanın yaş grubuna göre endokrinoloji uzman hekiminin yer aldığı sağlık
kurulu raporu ile bu hekimlerce reçete edilmesi halinde bedeli ödenir.
4.2.6.A-1- Çocuklarda somatropin kullanım ilkeleri;
(1) Tedaviye başlanabilmesi için hastanın çocuk endokrinolojisi uzmanı
tarafından en az 6 ay süreyle büyüme hızı izlendikten sonra bedeli karşılanır.
4.2.6.A-2 - Erişkinlerde somatropin kullanım ilkeleri;
(1) Erişkin hastalarda tedaviye başlama kriterleri aşağıda belirtilmiştir."""


def _ayristir(metin):
    satirlar = metin.split("\n")
    return maddeleri_ayristir(metin, [1] * len(satirlar))


def test_madde_numaralari_sirayla_yakalanir():
    sonuc = _ayristir(ORNEK)
    assert [m.madde_no for m in sonuc.maddeler] == [
        "4.2.6",
        "4.2.6.A",
        "4.2.6.A-1",
        "4.2.6.A-2",
    ]


def test_ust_madde_no_atanir():
    sonuc = _ayristir(ORNEK)
    ust = {m.madde_no: m.ust_madde_no for m in sonuc.maddeler}
    assert ust["4.2.6.A-1"] == "4.2.6.A"
    assert ust["4.2.6.A"] == "4.2.6"
    assert ust["4.2.6"] == "4.2"


def test_ham_metin_baslik_satirini_ve_govdeyi_icerir():
    sonuc = _ayristir(ORNEK)
    madde = next(m for m in sonuc.maddeler if m.madde_no == "4.2.6.A-1")
    assert madde.ham_metin.startswith("4.2.6.A-1")
    assert "6 ay süreyle büyüme hızı" in madde.ham_metin
    # bir sonraki maddenin metnini yutmamali
    assert "Erişkinlerde" not in madde.ham_metin


def test_baslik_ayiklanir():
    sonuc = _ayristir(ORNEK)
    madde = next(m for m in sonuc.maddeler if m.madde_no == "4.2.6.A")
    assert madde.baslik == "Büyüme hormonu bozuklukları"


@pytest.mark.parametrize(
    "aday, baslik, gerekce",
    [
        ("1", "Gleason skorunun 8 veya üzerinde olması", "seviye<2"),
        ("2.2.2.A", "(5) fıkrası göz önünde bulundurularak", "fikra_isareti"),
        ("1.8.3", "maddelerinde tanımlanan katılım payları alınmaz.", "kucuk_harf_baslangic"),
        ("1.8.1", ", 1.8.2 ve 1.8.3 maddelerinde tanımlanan", "noktalama_baslangic"),
    ],
)
def test_on_eleme_yanlis_pozitifleri_eler(aday, baslik, gerekce):
    assert on_eleme(aday, baslik) == gerekce


def test_baslik_satir_basina_capali_ama_kucuk_girinti_kabul_edilir():
    # Gercek metinde "   3.3.27 - Kanama durdurmada..." 3 bosluk girintili;
    # girinti tamamen yasaklanirsa bu madde kaybolur.
    ORNEK_GIRINTILI = "   3.3.27 - Kanama durdurmada kullanılan tıbbi malzemeler\n(1) govde metni."
    sonuc = _ayristir("3.3.26 - Onceki madde\n(1) govde.\n" + ORNEK_GIRINTILI)
    assert "3.3.27" in [m.madde_no for m in sonuc.maddeler]


def test_satir_ortasindaki_numara_baslik_sayilmaz():
    metin = "4.2.6 - Büyüme bozuklukları\n(1) Bu madde 4.2.7 - Diğer başlık ile birlikte uygulanır."
    sonuc = _ayristir(metin)
    assert [m.madde_no for m in sonuc.maddeler] == ["4.2.6"]


@pytest.mark.parametrize(
    "aday, baslik",
    [
        ("2.4.4.L", "Epidural Girişimler (Ek:RG-25/3/2017-30018)(84)"),
        ("3.3.11", "Ayakta ağız ve diş tedavilerinde tıbbi malzeme temin usulü"),
        ("4.2.68", "3,4 diaminopyridin kullanım ilkeleri"),
        ("3.500", "(üçbinbeşyüz) TL+KDV, yurt dışı uçuşlar için"),
    ],
)
def test_on_eleme_gercek_basliklari_gecirir(aday, baslik):
    # "3.500" burada gecer; onu eleyen sira dogrulamasidir, on eleme degil
    assert on_eleme(aday, baslik) is None


@pytest.mark.yavas
def test_gercek_pdf_ayristirmasi():
    from sut_kg.extract import metni_cikar

    metin, satir_sayfa = metni_cikar(config.HAM_PDF)
    sonuc = maddeleri_ayristir(metin, satir_sayfa)
    numaralar = [m.madde_no for m in sonuc.maddeler]

    # cakisma olmamali -- Neo4j unique constraint buna bagli
    assert len(numaralar) == len(set(numaralar))
    assert len(numaralar) > 450

    # 4.2.6 alt agaci tam olarak bu olmali
    # (siniri "." / "-" ile kontrol edilir; duz startswith "4.2.60"-"4.2.69"
    # gibi ilgisiz kardes maddeleri de yanlislikla yakalar)
    alt_agac = [
        n for n in numaralar
        if (n == "4.2.6" or n.startswith("4.2.6.") or n.startswith("4.2.6-"))
        and len(n) <= 9
    ]
    assert alt_agac == [
        "4.2.6", "4.2.6.A",
        "4.2.6.A-1", "4.2.6.A-2", "4.2.6.A-3", "4.2.6.A-4", "4.2.6.A-5",
        "4.2.6.B", "4.2.6.B-1", "4.2.6.B-2", "4.2.6.B-3",
    ]

    # belgedeki yazim hatasi duzeltilmis olmali
    assert ("2.4.4.İ-1-4", "2.4.4.İ.1-4") in {(d, h) for _, h, d in sonuc.duzeltmeler}
    assert "2.4.4.İ-1-4" in numaralar

    # binlik ayracli sayilar madde sayilmamali
    assert "3.500" not in numaralar
    assert "2.000" not in numaralar

    # sira disi red sayisi cok dusuk olmali
    sira_disi = [r for r in sonuc.redler if r.gerekce == "sira_disi"]
    assert len(sira_disi) <= 5
