"""Pipeline B deposu -- Neo4j graf ve native vektor indeksi."""

import numpy as np
from neo4j import GraphDatabase, Query, RoutingControl

from sut_kg import config
from sut_kg.modeller import Chunk, Madde
from sut_kg.text_to_cypher import cypher_dogrula

VEKTOR_INDEKSI = "chunk_embedding"
_YAZMA_PARTISI = 500


class Neo4jDeposu:
    def __init__(
        self,
        uri: str = config.NEO4J_URI,
        kullanici: str = config.NEO4J_USER,
        parola: str = config.NEO4J_PASSWORD,
    ) -> None:
        self._surucu = GraphDatabase.driver(uri, auth=(kullanici, parola))
        self._surucu.verify_connectivity()

    def kapat(self) -> None:
        self._surucu.close()

    def _calistir(self, cypher: str, **parametreler):
        return self._surucu.execute_query(cypher, **parametreler).records

    def sifirla(self) -> None:
        self._calistir("MATCH (n) DETACH DELETE n")

    def semayi_kur(self) -> None:
        self._calistir(
            "CREATE CONSTRAINT madde_no_unique IF NOT EXISTS "
            "FOR (m:Madde) REQUIRE m.madde_no IS UNIQUE"
        )
        self._calistir(
            "CREATE CONSTRAINT chunk_id_unique IF NOT EXISTS "
            "FOR (c:Chunk) REQUIRE c.chunk_id IS UNIQUE"
        )

    def maddeleri_yaz(self, maddeler: list[Madde]) -> None:
        cypher = """
        UNWIND $satirlar AS satir
        MERGE (m:Madde {madde_no: satir.madde_no})
        SET m.baslik = satir.baslik,
            m.ham_metin = satir.ham_metin,
            m.ust_madde_no = satir.ust_madde_no,
            m.seviye = satir.seviye,
            m.sayfa = satir.sayfa
        """
        for i in range(0, len(maddeler), _YAZMA_PARTISI):
            parti = [m.__dict__ for m in maddeler[i : i + _YAZMA_PARTISI]]
            self._calistir(cypher, satirlar=parti)

    def iliskileri_kur(self) -> None:
        """Cocuktan ebeveyne: (alt)-[:ALT_MADDESI]->(ust)."""
        self._calistir(
            """
            MATCH (alt:Madde) WHERE alt.ust_madde_no IS NOT NULL
            MATCH (ust:Madde {madde_no: alt.ust_madde_no})
            MERGE (alt)-[:ALT_MADDESI]->(ust)
            """
        )

    def chunklari_yaz(self, chunklar: list[Chunk], vektorler: np.ndarray) -> None:
        cypher = """
        UNWIND $satirlar AS satir
        MATCH (m:Madde {madde_no: satir.madde_no})
        MERGE (c:Chunk {chunk_id: satir.chunk_id})
        SET c.metin = satir.metin, c.sira = satir.sira
        MERGE (c)-[:PARCASI]->(m)
        WITH c, satir
        CALL db.create.setNodeVectorProperty(c, 'embedding', satir.embedding)
        """
        for i in range(0, len(chunklar), _YAZMA_PARTISI):
            parti = [
                {
                    "chunk_id": c.chunk_id,
                    "metin": c.metin,
                    "sira": c.sira,
                    "madde_no": c.madde_no,
                    "embedding": v.tolist(),
                }
                for c, v in zip(
                    chunklar[i : i + _YAZMA_PARTISI], vektorler[i : i + _YAZMA_PARTISI]
                )
            ]
            self._calistir(cypher, satirlar=parti)

    def vektor_indeksini_kur(self) -> None:
        self._calistir(
            f"""
            CREATE VECTOR INDEX {VEKTOR_INDEKSI} IF NOT EXISTS
            FOR (c:Chunk) ON (c.embedding)
            OPTIONS {{ indexConfig: {{
                `vector.dimensions`: {config.EMBEDDING_BOYUT},
                `vector.similarity_function`: 'cosine'
            }} }}
            """
        )
        self._calistir("CALL db.awaitIndexes()")

    def benzer_chunklar(self, vektor: np.ndarray, k: int = 5) -> list[tuple[Chunk, float]]:
        kayitlar = self._calistir(
            f"""
            CALL db.index.vector.queryNodes('{VEKTOR_INDEKSI}', $k, $vektor)
            YIELD node, score
            MATCH (node)-[:PARCASI]->(m:Madde)
            RETURN node.chunk_id AS chunk_id, node.metin AS metin, node.sira AS sira,
                   m.madde_no AS madde_no, m.baslik AS baslik, score
            ORDER BY score DESC
            """,
            k=k,
            vektor=vektor.tolist(),
        )
        return [
            (
                Chunk(
                    chunk_id=kayit["chunk_id"],
                    metin=kayit["metin"],
                    sira=kayit["sira"],
                    madde_no=kayit["madde_no"],
                    baslik=kayit["baslik"],
                ),
                float(kayit["score"]),
            )
            for kayit in kayitlar
        ]

    def cypher_ile_maddeleri_getir(
        self,
        cypher: str,
        madde_nolari: list[str],
        limit: int = config.GRAF_SONUC_TAVANI,
    ) -> list[Madde]:
        """Dogrulanmis text-to-Cypher sorgusunu calistirip maddeleri dondurur."""
        cypher_dogrula(cypher)
        kayitlar = self._surucu.execute_query(
            Query(cypher, timeout=config.CYPHER_QUERY_TIMEOUT),
            madde_nolari=madde_nolari,
            limit=limit,
            routing_=RoutingControl.READ,
        ).records
        return [self._madde_kur(kayit) for kayit in kayitlar]

    @staticmethod
    def _madde_kur(kayit) -> Madde:
        return Madde(
            madde_no=kayit["madde_no"],
            baslik=kayit["baslik"],
            ham_metin=kayit["ham_metin"],
            ust_madde_no=kayit["ust_madde_no"],
            seviye=kayit["seviye"],
            sayfa=kayit["sayfa"],
        )

    _ALANLAR = (
        "m.madde_no AS madde_no, m.baslik AS baslik, m.ham_metin AS ham_metin, "
        "m.ust_madde_no AS ust_madde_no, m.seviye AS seviye, m.sayfa AS sayfa"
    )

    def madde_getir(self, madde_no: str) -> Madde | None:
        kayitlar = self._calistir(
            f"MATCH (m:Madde {{madde_no: $no}}) RETURN {self._ALANLAR}", no=madde_no
        )
        return self._madde_kur(kayitlar[0]) if kayitlar else None

    def atalari_getir(self, madde_no: str, seviye: int = config.ATA_SEVIYE) -> list[Madde]:
        kayitlar = self._calistir(
            f"""
            MATCH (:Madde {{madde_no: $no}})-[:ALT_MADDESI*1..{seviye}]->(m:Madde)
            RETURN {self._ALANLAR}
            ORDER BY m.seviye DESC
            """,
            no=madde_no,
        )
        return [self._madde_kur(k) for k in kayitlar]

    def kardes_basliklari(self, madde_no: str) -> list[tuple[str, str]]:
        kayitlar = self._calistir(
            """
            MATCH (:Madde {madde_no: $no})-[:ALT_MADDESI]->(ust:Madde)
                  <-[:ALT_MADDESI]-(k:Madde)
            WHERE k.madde_no <> $no
            RETURN k.madde_no AS madde_no, k.baslik AS baslik
            ORDER BY k.madde_no
            """,
            no=madde_no,
        )
        return [(k["madde_no"], k["baslik"]) for k in kayitlar]

    def alt_agac(self, madde_no: str) -> list[Madde]:
        kayitlar = self._calistir(
            f"""
            MATCH (m:Madde)-[:ALT_MADDESI*0..]->(:Madde {{madde_no: $no}})
            RETURN {self._ALANLAR}
            ORDER BY m.seviye, m.madde_no
            """,
            no=madde_no,
        )
        return [self._madde_kur(k) for k in kayitlar]

    def sayilar(self) -> dict[str, int]:
        kayitlar = self._calistir(
            """
            MATCH (m:Madde) WITH count(m) AS madde
            OPTIONAL MATCH ()-[r:ALT_MADDESI]->() WITH madde, count(r) AS iliski
            OPTIONAL MATCH (c:Chunk) RETURN madde, iliski, count(c) AS chunk
            """
        )
        kayit = kayitlar[0]
        return {
            "madde": kayit["madde"],
            "alt_madde_iliskisi": kayit["iliski"],
            "chunk": kayit["chunk"],
        }
