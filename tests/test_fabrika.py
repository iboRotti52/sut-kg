import pytest

from sut_kg.pipelines.fabrika import pipeline_kur


def test_gecersiz_mod_hata_verir():
    with pytest.raises(ValueError, match="Bilinmeyen mod"):
        pipeline_kur("hibrit", gomucu=None)


def test_ata_seviye_negatif_olamaz():
    with pytest.raises(ValueError, match="negatif olamaz"):
        pipeline_kur("graph", gomucu=None, ata_seviye=-1)


def test_duz_mod_ata_seviyeyi_yok_sayar(monkeypatch):
    """duz pipeline'inin ata genisletmesi yok; bayrak onu etkilememeli."""
    import sut_kg.stores.chroma_store as cs

    monkeypatch.setattr(cs, "ChromaDeposu", lambda *a, **k: object())
    pipeline = pipeline_kur("duz", gomucu=None, ata_seviye=0)
    assert pipeline.ad == "duz"


def test_ata_seviye_graph_pipeline_a_gecer(monkeypatch):
    """--ata-seviye 0 ablasyonu gercekten GraphRAG'e ulasmali."""
    import sut_kg.stores.neo4j_store as ns

    monkeypatch.setattr(ns, "Neo4jDeposu", lambda *a, **k: object())
    pipeline = pipeline_kur("graph", gomucu=None, ata_seviye=0)
    assert pipeline._ata_seviye == 0

    from sut_kg import config

    varsayilan = pipeline_kur("graph", gomucu=None)
    assert varsayilan._ata_seviye == config.ATA_SEVIYE
