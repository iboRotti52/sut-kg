"""Pipeline B -- vektor cekirdegi + text-to-Cypher graf genisletmesi."""

from neo4j.exceptions import CypherSyntaxError

from sut_kg import config, numara
from sut_kg.modeller import Baglam, Chunk, GetirilenChunk, Madde
from sut_kg.text_to_cypher import TextToCypherUretici


class GraphRAG:
    ad = "graph"

    def __init__(
        self,
        depo,
        gomucu,
        cypher_uretici=None,
        baglam_tavani: int = config.BAGLAM_TAVANI,
        graf_sonuc_tavani: int = config.GRAF_SONUC_TAVANI,
    ) -> None:
        self._depo = depo
        self._gomucu = gomucu
        self._cypher_uretici = cypher_uretici or TextToCypherUretici()
        self._baglam_tavani = baglam_tavani
        self._graf_sonuc_tavani = graf_sonuc_tavani

    def ara(self, soru: str, k: int = 5, graf_genislet: bool = True) -> Baglam:
        vektor = self._gomucu.soruyu_gom(soru)
        bulunanlar = self._depo.benzer_chunklar(vektor, k=k)
        getirilenler = [GetirilenChunk(chunk=c, skor=s) for c, s in bulunanlar]

        chunk_havuzu: dict[str, dict[str, Chunk]] = {}
        for chunk, _ in bulunanlar:
            if chunk.madde_no is not None:
                chunk_havuzu.setdefault(chunk.madde_no, {})[chunk.chunk_id] = chunk

        cekirdek_metinler: dict[str, str] = {}
        for madde_no, chunklar in chunk_havuzu.items():
            sirali = sorted(chunklar.values(), key=lambda c: c.sira)
            cekirdek_metinler[madde_no] = "\n\n".join(c.metin for c in sirali)

        if not chunk_havuzu or not graf_genislet:
            return Baglam(
                getirilenler=getirilenler,
                metin=self._cekirdegi_birlestir(cekirdek_metinler),
            )

        madde_nolari = list(chunk_havuzu)
        cypher = self._cypher_uretici.uret(soru, madde_nolari)
        for deneme in range(3):
            try:
                graf_maddeleri = self._depo.cypher_ile_maddeleri_getir(
                    cypher, madde_nolari, limit=self._graf_sonuc_tavani
                )
                break
            except CypherSyntaxError as hata:
                if deneme == 2:
                    raise
                cypher = self._cypher_uretici.duzelt(
                    soru, madde_nolari, cypher, str(hata)
                )
        metin, eklenenler = self._baglami_kur(cekirdek_metinler, graf_maddeleri)

        return Baglam(
            getirilenler=getirilenler,
            metin=metin,
            graf_maddeleri=eklenenler,
            cypher_sorgusu=cypher,
        )

    @staticmethod
    def _cekirdegi_birlestir(cekirdek: dict[str, str]) -> str:
        return "\n\n---\n\n".join(
            metin
            for _, metin in sorted(
                cekirdek.items(), key=lambda x: numara.siralama_anahtari(x[0])
            )
        )

    def _baglami_kur(
        self, cekirdek: dict[str, str], graf_sonuclari: list[Madde]
    ) -> tuple[str, list[str]]:
        """Cekirdegi korur; modelin sectigi graf maddelerini sirayla sigdirir."""
        cekirdek_metni = self._cekirdegi_birlestir(cekirdek)
        parcalar = [cekirdek_metni] if cekirdek_metni else []
        eklenenler: list[str] = []
        gorulen = set(cekirdek)

        for madde in graf_sonuclari:
            if madde.madde_no in gorulen:
                continue
            aday = "\n\n---\n\n".join([*parcalar, madde.ham_metin])
            if len(aday) > self._baglam_tavani:
                continue
            parcalar.append(madde.ham_metin)
            eklenenler.append(madde.madde_no)
            gorulen.add(madde.madde_no)

        return "\n\n---\n\n".join(parcalar), eklenenler
