"""Pipeline A -- yapiyi bilmeyen duz RAG."""

from sut_kg.embedding import Gomucu
from sut_kg.modeller import Baglam
from sut_kg.stores.chroma_store import ChromaDeposu


class DuzRAG:
    ad = "duz"

    def __init__(self, depo: ChromaDeposu, gomucu: Gomucu) -> None:
        self._depo = depo
        self._gomucu = gomucu

    def ara(self, soru: str, k: int = 5) -> Baglam:
        vektor = self._gomucu.soruyu_gom(soru)
        getirilenler = self._depo.ara(vektor, k=k)
        metin = "\n\n---\n\n".join(g.chunk.metin for g in getirilenler)
        return Baglam(getirilenler=getirilenler, metin=metin)
