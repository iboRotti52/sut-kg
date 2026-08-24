"""CLI ve Streamlit'in paylastigi pipeline kurulumu."""

from sut_kg.modeller import Pipeline

MODLAR = ("duz", "graph")


def pipeline_kur(mod: str, gomucu, ata_seviye: int | None = None) -> Pipeline:
    """Modu adiyla kurar.

    `ata_seviye` yalnizca "graph" modunda anlamlidir ve ata genisletmesinin kac
    seviye yukari cikacagini belirler. `0` verildiginde genisletme tamamen kapanir;
    README'deki ablasyon olcumu bu sekilde tekrarlanabilir. None ise
    config.ATA_SEVIYE kullanilir.
    """
    if mod == "duz":
        from sut_kg.pipelines.duz_rag import DuzRAG
        from sut_kg.stores.chroma_store import ChromaDeposu

        return DuzRAG(ChromaDeposu(), gomucu)

    if mod == "graph":
        from sut_kg import config
        from sut_kg.pipelines.graph_rag import GraphRAG
        from sut_kg.stores.neo4j_store import Neo4jDeposu

        seviye = config.ATA_SEVIYE if ata_seviye is None else ata_seviye
        if seviye < 0:
            raise ValueError(f"ata_seviye negatif olamaz: {seviye}")
        return GraphRAG(Neo4jDeposu(), gomucu, ata_seviye=seviye)

    raise ValueError(f"Bilinmeyen mod: {mod}. Gecerli modlar: {', '.join(MODLAR)}")
