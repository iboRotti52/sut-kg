"""Iki bagimsiz chunk'lama stratejisi."""

import re

from sut_kg import config
from sut_kg.modeller import Chunk, Madde

_CUMLE_SONU = re.compile(r"[.!?]\s")
_FIKRA_SINIRI = re.compile(r"(?m)^\s*(?=\(\d{1,2}\)\s)")


def duz_chunkla(metin: str) -> list[Chunk]:
    """Yapiyi tamamen yok sayar; sabit boyutlu, ortusen parcalar uretir.

    Uretilen Chunk'larda madde_no ve baslik bilerek None birakilir --
    Pipeline A'nin madde bilgisine erisimi olmamalidir.
    """
    boyut = config.DUZ_CHUNK_BOYUT
    adim = boyut - config.DUZ_CHUNK_OVERLAP

    chunklar: list[Chunk] = []
    baslangic = 0
    sira = 0
    while baslangic < len(metin):
        bitis = min(baslangic + boyut, len(metin))
        parca = metin[baslangic:bitis]

        # Son chunk degilse cumle sinirina yasla.
        if bitis < len(metin):
            eslesmeler = list(_CUMLE_SONU.finditer(parca))
            if eslesmeler and eslesmeler[-1].end() > boyut // 2:
                parca = parca[: eslesmeler[-1].end()]

        if parca.strip():
            chunklar.append(Chunk(chunk_id=f"duz-{sira}", metin=parca.strip(), sira=sira))
            sira += 1

        baslangic += max(adim, len(parca) - config.DUZ_CHUNK_OVERLAP)

    return chunklar


def _sert_boluntule(metin: str) -> list[str]:
    tavan = config.MADDE_CHUNK_SERT_TAVAN
    if len(metin) <= tavan:
        return [metin]
    adim = tavan - config.MADDE_CHUNK_SERT_OVERLAP
    return [metin[i : i + tavan] for i in range(0, len(metin), adim)]


def madde_chunkla(maddeler: list[Madde]) -> list[Chunk]:
    """Madde sinirini asmadan boler; her parcaya madde basligini ekler."""
    chunklar: list[Chunk] = []

    for madde in maddeler:
        govde = madde.ham_metin.strip()
        if len(govde) <= config.MADDE_CHUNK_ESIK:
            parcalar = [govde]
        else:
            parcalar = [p.strip() for p in _FIKRA_SINIRI.split(govde) if p.strip()]
            parcalar = [k for p in (parcalar or [govde]) for k in _sert_boluntule(p)]

        baslik_satiri = f"{madde.madde_no} - {madde.baslik}"
        for sira, parca in enumerate(parcalar):
            chunklar.append(
                Chunk(
                    chunk_id=f"{madde.madde_no}#{sira}",
                    metin=f"{baslik_satiri}\n{parca}",
                    sira=sira,
                    madde_no=madde.madde_no,
                    baslik=madde.baslik,
                )
            )

    return chunklar
