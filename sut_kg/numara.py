"""SUT madde numaralarinin dilbilgisi -- saf fonksiyonlar."""

import re

_AYRAC = re.compile(r"[.\-]")
_SON_BILESEN = re.compile(r"^(.*)[.\-][^.\-]+$")


def bilesenler(no: str) -> list[str]:
    return _AYRAC.split(no)


def seviye(no: str) -> int:
    return len(bilesenler(no))


def ust_madde_no(no: str) -> str | None:
    eslesme = _SON_BILESEN.match(no)
    return eslesme.group(1) if eslesme else None


def atalar(no: str) -> list[str]:
    """Kokten uzaga dogru tum ust madde numaralari."""
    sonuc: list[str] = []
    mevcut = ust_madde_no(no)
    while mevcut is not None:
        sonuc.append(mevcut)
        mevcut = ust_madde_no(mevcut)
    return sonuc
