"""Pipeline B -- vektor aramasi + graf uzerinden baglam genisletme."""

from sut_kg import config, numara
from sut_kg.modeller import Baglam, Chunk, GetirilenChunk


class GraphRAG:
    ad = "graph"

    def __init__(
        self,
        depo,
        gomucu,
        ata_seviye: int = config.ATA_SEVIYE,
        baglam_tavani: int = config.BAGLAM_TAVANI,
    ) -> None:
        self._depo = depo
        self._gomucu = gomucu
        self._ata_seviye = ata_seviye
        self._baglam_tavani = baglam_tavani

    def ara(self, soru: str, k: int = 5) -> Baglam:
        vektor = self._gomucu.soruyu_gom(soru)
        bulunanlar = self._depo.benzer_chunklar(vektor, k=k)

        getirilenler = [GetirilenChunk(chunk=c, skor=s) for c, s in bulunanlar]

        # Cekirdek: madde basina, o maddeden gelen tum top-k chunk'lari `sira`ya
        # gore birlestir; chunk_id ile tekillestir. Boylece ayni maddeden birden
        # fazla chunk top-k'ya girdiginde hicbiri baglamdan sessizce dusmez.
        chunk_havuzu: dict[str, dict[str, Chunk]] = {}
        for chunk, _ in bulunanlar:
            chunk_havuzu.setdefault(chunk.madde_no, {})[chunk.chunk_id] = chunk

        cekirdek_metinler: dict[str, str] = {}
        for madde_no, chunklar in chunk_havuzu.items():
            sirali = sorted(chunklar.values(), key=lambda c: c.sira)
            cekirdek_metinler[madde_no] = "\n\n".join(c.metin for c in sirali)

        ata_zincirleri: dict[str, list[str]] = {}
        kardes_basliklari: dict[str, list[str]] = {}
        ata_metinleri: dict[str, str] = {}

        for madde_no in chunk_havuzu:
            atalar = self._depo.atalari_getir(madde_no, seviye=self._ata_seviye)
            ata_zincirleri[madde_no] = [a.madde_no for a in atalar]
            for ata in atalar:
                if ata.madde_no not in cekirdek_metinler:
                    ata_metinleri[ata.madde_no] = ata.ham_metin

            kardesler = self._depo.kardes_basliklari(madde_no)
            kardes_basliklari[madde_no] = [
                f"{no} - {b}" for no, b in kardesler if no not in cekirdek_metinler
            ]

        metin = self._baglami_kur(cekirdek_metinler, ata_metinleri, kardes_basliklari)
        return Baglam(
            getirilenler=getirilenler,
            metin=metin,
            ata_zincirleri=ata_zincirleri,
            kardes_basliklari=kardes_basliklari,
        )

    def _baglami_kur(
        self,
        cekirdek: dict[str, str],
        atalar: dict[str, str],
        kardesler: dict[str, list[str]],
    ) -> str:
        kardes_bloklari = [
            "Yakın maddeler: " + "; ".join(basliklar)
            for basliklar in kardesler.values()
            if basliklar
        ]

        def birlestir(ata_havuzu: dict[str, str], kardesleri_kat: bool) -> str:
            parcalar = {**ata_havuzu, **cekirdek}
            sirali = sorted(parcalar.items(), key=lambda x: numara.siralama_anahtari(x[0]))
            govde = "\n\n---\n\n".join(metin for _, metin in sirali)
            if kardesleri_kat and kardes_bloklari:
                govde += "\n\n---\n\n" + "\n".join(kardes_bloklari)
            return govde

        metin = birlestir(atalar, kardesleri_kat=True)
        if len(metin) <= self._baglam_tavani:
            return metin

        # 1. adim: kardes basliklarini at
        metin = birlestir(atalar, kardesleri_kat=False)
        if len(metin) <= self._baglam_tavani:
            return metin

        # 2. adim: en uzak atalardan baslayarak kirp (dusuk seviye = uzak ata)
        kalan = dict(atalar)
        for madde_no in sorted(kalan, key=lambda n: numara.seviye(n)):
            del kalan[madde_no]
            metin = birlestir(kalan, kardesleri_kat=False)
            if len(metin) <= self._baglam_tavani:
                return metin

        # Cekirdek chunk'lar asla kirpilmaz.
        return birlestir({}, kardesleri_kat=False)
