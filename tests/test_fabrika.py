import pytest

from sut_kg.pipelines.fabrika import pipeline_kur


def test_gecersiz_mod_hata_verir():
    with pytest.raises(ValueError, match="Bilinmeyen mod"):
        pipeline_kur("hibrit", gomucu=None)


def test_duz_pipeline_kurulur(monkeypatch):
    import sut_kg.stores.chroma_store as cs

    monkeypatch.setattr(cs, "ChromaDeposu", lambda *a, **k: object())
    pipeline = pipeline_kur("duz", gomucu=None)
    assert pipeline.ad == "duz"


def test_graph_pipeline_text_to_cypher_uretici_icerir(monkeypatch):
    import sut_kg.stores.neo4j_store as ns

    monkeypatch.setattr(ns, "Neo4jDeposu", lambda *a, **k: object())
    pipeline = pipeline_kur("graph", gomucu=None)
    assert pipeline._cypher_uretici is not None
