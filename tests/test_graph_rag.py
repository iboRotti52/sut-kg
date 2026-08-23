import numpy as np

from sut_kg.modeller import Chunk, Madde
from sut_kg.pipelines.graph_rag import GraphRAG

MADDELER = {
    "4.2.6": Madde("4.2.6", "Büyüme bozuklukları", "4.2.6 - Büyüme bozuklukları", "4.2", 3, 100),
    "4.2.6.A": Madde(
        "4.2.6.A",
        "Büyüme hormonu bozuklukları",
        "4.2.6.A - Büyüme hormonu bozuklukları\n(1) Rapor en fazla 1 yıl süreyle geçerlidir.",
        "4.2.6",
        4,
        100,
    ),
    "4.2.6.A-1": Madde(
        "4.2.6.A-1", "Çocuklarda somatropin", "4.2.6.A-1 govde", "4.2.6.A", 5, 101
    ),
}


class SahteDepo:
    def benzer_chunklar(self, vektor, k=5):
        chunk = Chunk(
            "4.2.6.A-1#0",
            "4.2.6.A-1 - Çocuklarda somatropin\n(1) Çocuk endokrinolojisi uzmanı izler.",
            0,
            "4.2.6.A-1",
            "Çocuklarda somatropin",
        )
        return [(chunk, 0.91)]

    def atalari_getir(self, madde_no, seviye=2):
        zincir = {"4.2.6.A-1": ["4.2.6.A", "4.2.6"]}.get(madde_no, [])
        return [MADDELER[n] for n in zincir[:seviye]]

    def kardes_basliklari(self, madde_no):
        return [("4.2.6.A-2", "Erişkinlerde somatropin")]


class SahteGomucu:
    def soruyu_gom(self, soru):
        return np.zeros(768)


def _pipeline(**kwargs):
    return GraphRAG(SahteDepo(), SahteGomucu(), **kwargs)


def test_bulunan_chunk_baglamda_yer_alir():
    baglam = _pipeline().ara("Büyüme hormonu raporunu kim düzenler?")
    assert "Çocuk endokrinolojisi uzmanı izler" in baglam.metin
    assert baglam.getirilenler[0].chunk.madde_no == "4.2.6.A-1"


def test_ata_maddenin_metni_baglama_eklenir():
    # Saf RAG'in goremedigi kural: ust maddedeki "1 yil" hukmu
    baglam = _pipeline().ara("Büyüme hormonu raporunu kim düzenler?")
    assert "Rapor en fazla 1 yıl süreyle geçerlidir" in baglam.metin


def test_ata_zinciri_raporlanir():
    baglam = _pipeline().ara("soru")
    assert baglam.ata_zincirleri["4.2.6.A-1"] == ["4.2.6.A", "4.2.6"]


def test_kardesler_sadece_baslik_duzeyinde_gelir():
    baglam = _pipeline().ara("soru")
    assert baglam.kardes_basliklari["4.2.6.A-1"] == ["4.2.6.A-2 - Erişkinlerde somatropin"]
    assert "4.2.6.A-2 - Erişkinlerde somatropin" in baglam.metin


def test_baglam_madde_sirasina_gore_dizilir():
    baglam = _pipeline().ara("soru")
    assert baglam.metin.index("4.2.6 -") < baglam.metin.index("4.2.6.A -")
    assert baglam.metin.index("4.2.6.A -") < baglam.metin.index("4.2.6.A-1 -")


def test_tavan_asilinca_bulunan_chunk_korunur():
    baglam = _pipeline(baglam_tavani=90).ara("soru")
    # once kardesler, sonra en uzak atalar kirpilir; chunk her zaman kalir
    assert "Çocuk endokrinolojisi uzmanı izler" in baglam.metin
    assert "4.2.6.A-2" not in baglam.metin
    assert len(baglam.metin) <= 90 + len(baglam.getirilenler[0].chunk.metin)
