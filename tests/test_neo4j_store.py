import numpy as np
import pytest

from sut_kg import config
from sut_kg.modeller import Chunk, Madde
from sut_kg.stores.neo4j_store import Neo4jDeposu

pytestmark = pytest.mark.neo4j

MADDELER = [
    Madde("4.2.6", "Büyüme bozuklukları", "4.2.6 govde", "4.2", 3, 100),
    Madde("4.2.6.A", "Büyüme hormonu bozuklukları", "4.2.6.A govde", "4.2.6", 4, 100),
    Madde("4.2.6.A-1", "Çocuklarda somatropin", "4.2.6.A-1 govde", "4.2.6.A", 5, 101),
    Madde("4.2.6.A-2", "Erişkinlerde somatropin", "4.2.6.A-2 govde", "4.2.6.A", 5, 102),
]


@pytest.fixture
def depo():
    try:
        d = Neo4jDeposu(config.NEO4J_URI, config.NEO4J_USER, config.NEO4J_PASSWORD)
    except Exception as hata:
        pytest.skip(f"Neo4j erisilemiyor: {hata}")
    d.sifirla()
    d.semayi_kur()
    yield d
    d.kapat()


def test_maddeler_ve_alt_madde_iliskisi(depo):
    depo.maddeleri_yaz(MADDELER)
    depo.iliskileri_kur()

    madde = depo.madde_getir("4.2.6.A-1")
    assert madde.baslik == "Çocuklarda somatropin"

    atalar = depo.atalari_getir("4.2.6.A-1", seviye=2)
    assert [a.madde_no for a in atalar] == ["4.2.6.A", "4.2.6"]


def test_ata_seviyesi_sinirlanir(depo):
    depo.maddeleri_yaz(MADDELER)
    depo.iliskileri_kur()
    assert len(depo.atalari_getir("4.2.6.A-1", seviye=1)) == 1


def test_kardes_basliklari(depo):
    depo.maddeleri_yaz(MADDELER)
    depo.iliskileri_kur()
    kardesler = depo.kardes_basliklari("4.2.6.A-1")
    assert kardesler == [("4.2.6.A-2", "Erişkinlerde somatropin")]


def test_chunk_vektor_aramasi_madde_uzerinden_doner(depo):
    depo.maddeleri_yaz(MADDELER)
    depo.iliskileri_kur()

    chunklar = [
        Chunk("4.2.6.A-1#0", "somatropin metni", 0, "4.2.6.A-1", "Çocuklarda somatropin"),
        Chunk("4.2.6.A-2#0", "eriskin metni", 0, "4.2.6.A-2", "Erişkinlerde somatropin"),
    ]
    vektorler = np.zeros((2, config.EMBEDDING_BOYUT))
    vektorler[0, 0] = 1.0
    vektorler[1, 1] = 1.0

    depo.chunklari_yaz(chunklar, vektorler)
    depo.vektor_indeksini_kur()

    sorgu = np.zeros(config.EMBEDDING_BOYUT)
    sorgu[0] = 1.0
    sonuc = depo.benzer_chunklar(sorgu, k=2)

    assert sonuc[0][0].chunk_id == "4.2.6.A-1#0"
    # madde_no PARCASI iliskisi uzerinden gelir, Chunk'ta kopya tutulmaz
    assert sonuc[0][0].madde_no == "4.2.6.A-1"
    assert sonuc[0][1] > sonuc[1][1]


def test_sayilar(depo):
    depo.maddeleri_yaz(MADDELER)
    depo.iliskileri_kur()
    sayilar = depo.sayilar()
    assert sayilar["madde"] == 4
    assert sayilar["alt_madde_iliskisi"] == 3
