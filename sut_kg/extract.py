"""PDF'ten metin ve satir->sayfa haritasi cikarir."""

import re
from pathlib import Path

from pypdf import PdfReader

# Satir sonu tirelemesi: kucuk harf + tire + satir sonu + kucuk harf.
# Buyuk harf veya rakam gelirse birlestirilmez -- "RG-\n9/5/2024" gibi
# mevzuat etiketleri ve madde ayraclari bozulmasin diye.
_TIRELEME = re.compile(r"(?<=[a-zçğıöşü])-\n(?=[a-zçğıöşü])")


def tirelemeleri_birlestir(metin: str) -> str:
    return _TIRELEME.sub("", metin)


def sayfa_metinleri(pdf_yolu: Path) -> list[str]:
    okuyucu = PdfReader(str(pdf_yolu))
    return [(sayfa.extract_text() or "") for sayfa in okuyucu.pages]


def metni_cikar(pdf_yolu: Path) -> tuple[str, list[int]]:
    """Tam metni ve her satirin hangi sayfadan geldigini dondurur."""
    satirlar: list[str] = []
    satir_sayfa: list[int] = []

    for sayfa_no, sayfa_metni in enumerate(sayfa_metinleri(pdf_yolu), start=1):
        sayfa_metni = tirelemeleri_birlestir(sayfa_metni)
        for satir in sayfa_metni.split("\n"):
            satirlar.append(satir.rstrip())
            satir_sayfa.append(sayfa_no)

    return "\n".join(satirlar), satir_sayfa
