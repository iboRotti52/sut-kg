"""CLI ve Streamlit'in paylastigi pipeline kurulumu."""

from sut_kg.modeller import Pipeline

MODLAR = ("duz", "graph")


def pipeline_kur(mod: str, gomucu) -> Pipeline:
    """Modu adiyla kurar.

    Graph modunda traversal bicimini ve derinligini text-to-Cypher modeli belirler.
    """
    if mod == "duz":
        from sut_kg.pipelines.duz_rag import DuzRAG
        from sut_kg.stores.chroma_store import ChromaDeposu

        return DuzRAG(ChromaDeposu(), gomucu)

    if mod == "graph":
        from sut_kg.pipelines.graph_rag import GraphRAG
        from sut_kg.stores.neo4j_store import Neo4jDeposu

        return GraphRAG(Neo4jDeposu(), gomucu)

    raise ValueError(f"Bilinmeyen mod: {mod}. Gecerli modlar: {', '.join(MODLAR)}")
