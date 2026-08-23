from sut_kg import config


def test_yollar_proje_kokunden_turetilir():
    assert config.HAM_PDF.name == "sgk.pdf"
    assert config.HAM_PDF.parent.name == "raw"
    assert config.CHROMA_DIZIN.parent == config.VERI


def test_sabitler_spec_ile_uyumlu():
    assert config.EMBEDDING_MODELI == "intfloat/multilingual-e5-base"
    assert config.EMBEDDING_BOYUT == 768
    assert config.DUZ_CHUNK_BOYUT == 800
    assert config.DUZ_CHUNK_OVERLAP == 100
    assert config.MADDE_CHUNK_ESIK == 1200
    assert config.ATA_SEVIYE == 2


def test_neo4j_varsayilanlari_bolt():
    assert config.NEO4J_URI.startswith("bolt://")
