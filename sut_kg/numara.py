"""SUT madde numaralarinin dilbilgisi -- saf fonksiyonlar."""

import re
from itertools import product

_AYRAC = re.compile(r"[.\-]")
_SON_BILESEN = re.compile(r"^(.*)[.\-][^.\-]+$")

# SUT'un harf bileseninde kullandigi Turk alfabesi sirasi.
HARFLER = "ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ"

# Belge kokunun ortuk numarasi. Ilk gercek baslik "1.1" bunun cocugu olarak dogrulanir.
KOK = "1"

_MAKS_ARDIL_MESAFE = 3
_MAKS_VARYANT_AYRACI = 6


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


def _son(no: str) -> str:
    return bilesenler(no)[-1]


def _mesafe(baslangic: str, hedef: str) -> int | None:
    """Ayni turden iki bilesen arasindaki isaretli mesafe; tur farkliysa None."""
    if baslangic.isdigit() and hedef.isdigit():
        return int(hedef) - int(baslangic)
    if baslangic in HARFLER and hedef in HARFLER:
        return HARFLER.index(hedef) - HARFLER.index(baslangic)
    return None


def _makul_ilk_cocuk(bilesen: str) -> bool:
    """Bir alt maddenin ilk cocugu olarak makul mu? '500'/'000' degil, '1'/'2'/'A'/'B' evet."""
    if bilesen.isdigit():
        # len == 1 sarti "000" gibi sifirla doldurulmus binlik gruplarini eler;
        # int("000") <= 2 tek basina yeterli degil, cunku 0 da <= 2'dir.
        return len(bilesen) == 1 and int(bilesen) <= 2
    return bilesen in HARFLER and HARFLER.index(bilesen) <= 1


def cocugu_mu(aday: str, mevcut: str) -> bool:
    return ust_madde_no(aday) == mevcut and _makul_ilk_cocuk(_son(aday))


def ardili_mi(aday: str, mevcut: str) -> bool:
    if ust_madde_no(aday) != ust_madde_no(mevcut):
        return False
    mesafe = _mesafe(_son(mevcut), _son(aday))
    return mesafe is not None and 1 <= mesafe <= _MAKS_ARDIL_MESAFE


def _zincir_makul(ata: str, aday: str) -> bool:
    """ata'dan aday'a inen her adim makul bir ilk cocuk mu?"""
    yol = [aday, *atalar(aday)]
    yol = yol[: yol.index(ata)]
    return all(_makul_ilk_cocuk(_son(dugum)) for dugum in yol)


def gecerli_baslik_mi(aday: str, mevcut: str) -> bool:
    if seviye(aday) < 2:
        return False
    refler = (mevcut, *atalar(mevcut))
    for dugum in (aday, *atalar(aday)):
        for ref in refler:
            if cocugu_mu(dugum, ref) or ardili_mi(dugum, ref):
                if dugum == aday or _zincir_makul(dugum, aday):
                    return True
    return False


def ayrac_varyantlari(no: str) -> list[str]:
    """Numaradaki her ayraci '.' ve '-' olarak deneyen tum kombinasyonlar."""
    parcalar = bilesenler(no)
    ayrac_sayisi = len(parcalar) - 1
    if ayrac_sayisi == 0 or ayrac_sayisi > _MAKS_VARYANT_AYRACI:
        return [no]

    sonuc: list[str] = []
    for ayraclar in product(".-", repeat=ayrac_sayisi):
        varyant = parcalar[0]
        for ayrac, parca in zip(ayraclar, parcalar[1:]):
            varyant += ayrac + parca
        sonuc.append(varyant)
    return sonuc


def _ayrac_farki(a: str, b: str) -> int:
    return sum(
        1 for x, y in zip(_AYRAC.findall(a), _AYRAC.findall(b)) if x != y
    )


def siralama_anahtari(no: str) -> tuple:
    """Dogal siralama: 4.2.9 < 4.2.10, harfler Turk alfabesi sirasinda."""
    anahtar = []
    for bilesen in bilesenler(no):
        if bilesen.isdigit():
            anahtar.append((0, int(bilesen), ""))
        else:
            indeks = HARFLER.index(bilesen) if bilesen in HARFLER else len(HARFLER)
            anahtar.append((1, indeks, bilesen))
    return tuple(anahtar)


def duzelt(aday: str, mevcut: str) -> str | None:
    """Sira dogrulamasi basarisizsa en az ayrac degisikligiyle gecerli olani dondur."""
    gecerliler = [
        v for v in ayrac_varyantlari(aday) if v != aday and gecerli_baslik_mi(v, mevcut)
    ]
    if not gecerliler:
        return None
    en_az = min(_ayrac_farki(aday, v) for v in gecerliler)
    adaylar = [v for v in gecerliler if _ayrac_farki(aday, v) == en_az]
    return adaylar[0] if len(adaylar) == 1 else None
