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

        # Metnin sonuna ulasildi: bir sonraki adim yalnizca kuyruktaki artigi
        # tekrar tekrar chunk'lardi. Ilerleme tabani (max(1, ...)) kuyrukta
        # len(parca) < DUZ_CHUNK_OVERLAP oldugunda 1 karaktere iner ve her
        # karakter icin bir dejenere chunk uretirdi; burada donguyu kesiyoruz.
        if bitis >= len(metin):
            break

        baslangic += max(1, len(parca) - config.DUZ_CHUNK_OVERLAP)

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

        # Eğer govde madde numarasıyla başlıyorsa (başlık satırıysa) ilk satırı sil
        # Türkçe harfleri de kapsayacak şekilde tam eşleşme yap
        if govde:
            ilk_satir, _, kalan = govde.partition("\n")
            if ilk_satir.lstrip().startswith(madde.madde_no):
                govde = kalan.strip()

        baslik_satiri = f"{madde.madde_no} - {madde.baslik}"

        # Gövdesi olmayan madde için tek başlık chunk
        if not govde:
            chunklar.append(
                Chunk(
                    chunk_id=f"{madde.madde_no}#0",
                    metin=baslik_satiri,
                    sira=0,
                    madde_no=madde.madde_no,
                    baslik=madde.baslik,
                )
            )
        elif len(govde) <= config.MADDE_CHUNK_ESIK:
            # Kısa madde
            chunklar.append(
                Chunk(
                    chunk_id=f"{madde.madde_no}#0",
                    metin=f"{baslik_satiri}\n{govde}",
                    sira=0,
                    madde_no=madde.madde_no,
                    baslik=madde.baslik,
                )
            )
        else:
            # Uzun madde - fıkra sınırından bölme
            parcalar = [p.strip() for p in _FIKRA_SINIRI.split(govde) if p.strip()]
            parcalar = [k for p in (parcalar or [govde]) for k in _sert_boluntule(p)]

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
