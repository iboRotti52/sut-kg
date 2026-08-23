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

_CHUNK_TEK = Chunk(
    "4.2.6.A-1#0",
    "4.2.6.A-1 - Çocuklarda somatropin\n(1) Çocuk endokrinolojisi uzmanı izler.",
    0,
    "4.2.6.A-1",
    "Çocuklarda somatropin",
)

# Ayni maddenin ikinci parcasi -- sira=1, tipik olarak buyuk bir maddenin
# birden fazla chunk'a bolunmus hali.
_CHUNK_AYNI_MADDE_2 = Chunk(
    "4.2.6.A-1#1",
    "Kemik yaşı yıllık olarak değerlendirilir.",
    1,
    "4.2.6.A-1",
    "Çocuklarda somatropin",
)

_CHUNK_4_2_9 = Chunk(
    "4.2.9#0",
    "4.2.9 - Tiroid bozuklukları\n(1) Endokrinoloji uzmanınca izlenir.",
    0,
    "4.2.9",
    "Tiroid bozuklukları",
)

_CHUNK_4_2_10 = Chunk(
    "4.2.10#0",
    "4.2.10 - Adrenal yetmezlik\n(1) Kortizol düzeyleri takip edilir.",
    0,
    "4.2.10",
    "Adrenal yetmezlik",
)

# Kardes olarak raporlanan "4.2.6.A-2"nin kendisi de top-k'ya girerse.
_CHUNK_KARDES = Chunk(
    "4.2.6.A-2#0",
    "4.2.6.A-2 - Erişkinlerde somatropin\n(1) Erişkin endokrinoloji uzmanınca izlenir.",
    0,
    "4.2.6.A-2",
    "Erişkinlerde somatropin",
)


class SahteDepo:
    def __init__(self, sonuclar=None):
        self._sonuclar = sonuclar if sonuclar is not None else [(_CHUNK_TEK, 0.91)]

    def benzer_chunklar(self, vektor, k=5):
        return self._sonuclar[:k]

    def atalari_getir(self, madde_no, seviye=2):
        zincir = {"4.2.6.A-1": ["4.2.6.A", "4.2.6"]}.get(madde_no, [])
        return [MADDELER[n] for n in zincir[:seviye]]

    def kardes_basliklari(self, madde_no):
        return [("4.2.6.A-2", "Erişkinlerde somatropin")]


class SahteGomucu:
    def soruyu_gom(self, soru):
        return np.zeros(768)


def _pipeline(depo=None, **kwargs):
    return GraphRAG(depo if depo is not None else SahteDepo(), SahteGomucu(), **kwargs)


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


def test_ayni_maddeden_coklu_chunk_hepsi_baglamda_yer_alir():
    # Regresyon testi: madde_no'ya gore anahtarlanan bir sozluk kullanilirsa
    # ayni maddeden gelen ikinci chunk sessizce baglamdan duserdi.
    depo = SahteDepo([(_CHUNK_AYNI_MADDE_2, 0.90), (_CHUNK_TEK, 0.91)])
    baglam = _pipeline(depo=depo).ara("soru", k=2)
    assert "Çocuk endokrinolojisi uzmanı izler" in baglam.metin
    assert "Kemik yaşı yıllık olarak değerlendirilir" in baglam.metin


def test_farkli_maddelerden_gelen_chunklar_dogal_sirada_dizilir():
    depo = SahteDepo([(_CHUNK_4_2_10, 0.95), (_CHUNK_4_2_9, 0.90)])
    baglam = _pipeline(depo=depo).ara("soru", k=2)
    assert baglam.metin.index("4.2.9 -") < baglam.metin.index("4.2.10 -")


def test_ayni_maddenin_chunklari_sira_sirasina_gore_birlestirilir():
    # _CHUNK_AYNI_MADDE_2 (sira=1) skor sirasinda once geliyor ama govdede
    # _CHUNK_TEK (sira=0) once yer almali.
    depo = SahteDepo([(_CHUNK_AYNI_MADDE_2, 0.92), (_CHUNK_TEK, 0.91)])
    baglam = _pipeline(depo=depo).ara("soru", k=2)
    assert baglam.metin.index("Çocuk endokrinolojisi uzmanı izler") < baglam.metin.index(
        "Kemik yaşı yıllık olarak değerlendirilir"
    )


def test_kardes_zaten_cekirdekte_ise_tekrar_listelenmez():
    # "4.2.6.A-2" hem 4.2.6.A-1'in kardesi hem de kendisi top-k'da ise
    # "Yakin maddeler" satirinda gurultu olarak tekrarlanmamali.
    depo = SahteDepo([(_CHUNK_TEK, 0.91), (_CHUNK_KARDES, 0.85)])
    baglam = _pipeline(depo=depo).ara("soru", k=2)
    assert baglam.kardes_basliklari["4.2.6.A-1"] == []
