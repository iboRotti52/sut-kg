"""Pipeline A deposu -- gomulu Chroma."""

from pathlib import Path

import numpy as np

from sut_kg import config
from sut_kg.modeller import Chunk, GetirilenChunk

# Chroma koleksiyon adi 3-512 karakter olmali; kisa ad InvalidArgumentError verir.
KOLEKSIYON = "sut_duz"
_YAZMA_PARTISI = 1000


class ChromaDeposu:
    def __init__(self, dizin: Path = config.CHROMA_DIZIN) -> None:
        import chromadb

        dizin.mkdir(parents=True, exist_ok=True)
        self._istemci = chromadb.PersistentClient(path=str(dizin))
        self._koleksiyon = self._istemci.get_or_create_collection(
            name=KOLEKSIYON,
            configuration={"hnsw": {"space": "cosine"}},
        )

    def sifirla(self) -> None:
        self._istemci.delete_collection(KOLEKSIYON)
        self._koleksiyon = self._istemci.get_or_create_collection(
            name=KOLEKSIYON,
            configuration={"hnsw": {"space": "cosine"}},
        )

    def yaz(self, chunklar: list[Chunk], vektorler: np.ndarray) -> None:
        for i in range(0, len(chunklar), _YAZMA_PARTISI):
            parti = chunklar[i : i + _YAZMA_PARTISI]
            self._koleksiyon.add(
                ids=[c.chunk_id for c in parti],
                embeddings=vektorler[i : i + _YAZMA_PARTISI].tolist(),
                documents=[c.metin for c in parti],
                # madde_no None oldugu icin metadata'ya yazilmaz: Chroma None kabul etmez
                # ve Pipeline A'nin madde bilgisi zaten olmamalidir.
                metadatas=[{"sira": c.sira} for c in parti],
            )

    def ara(self, vektor: np.ndarray, k: int = 5) -> list[GetirilenChunk]:
        sonuc = self._koleksiyon.query(query_embeddings=[vektor.tolist()], n_results=k)
        getirilenler: list[GetirilenChunk] = []
        for chunk_id, metin, metadata, mesafe in zip(
            sonuc["ids"][0],
            sonuc["documents"][0],
            sonuc["metadatas"][0],
            sonuc["distances"][0],
        ):
            getirilenler.append(
                GetirilenChunk(
                    chunk=Chunk(chunk_id=chunk_id, metin=metin, sira=int(metadata["sira"])),
                    # Chroma kosinus MESAFESI dondurur; benzerlik = 1 - mesafe
                    skor=1.0 - float(mesafe),
                )
            )
        return getirilenler

    def sayi(self) -> int:
        return self._koleksiyon.count()
