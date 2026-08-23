"""Metni madde hiyerarsisine ayristirir."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

from sut_kg import numara
from sut_kg.modeller import Madde, RedKaydi

# Possessive quantifier (*+) sart: geri izleme kapali olmali ki
# "1.8.1, 1.8.2 ve ..." satirinda numara "1.8"e kisalip yanlis eslesmesin.
ADAY_DESENI = re.compile(
    r"^\s{0,4}"
    r"(\d{1,2}(?:[.\-](?:\d{1,3}|[A-ZÇĞİÖŞÜ]))*+)"
    r"\s*[-–—]?\s*"
    r"(\S.*)$"
)

_KUCUK_HARFLER = "abcçdefgğhıijklmnoöprsştuüvyz"
_FIKRA_ISARETI = re.compile(r"^\(\d")

# Iki ayni numarali baslik bu kadar yakinsa oncekinin govdesiz oldugu kabul edilir.
_STUB_ESIGI = 3


@dataclass
class AyristirmaSonucu:
    maddeler: list[Madde]
    redler: list[RedKaydi]
    duzeltmeler: list[tuple[int, str, str]]  # satir_no, ham, duzeltilmis


def on_eleme(aday: str, baslik: str) -> str | None:
    """Sira dogrulamasindan once ucuz eleme; gecerse None doner."""
    if numara.seviye(aday) < 2:
        return "seviye<2"
    if _FIKRA_ISARETI.match(baslik):
        return "fikra_isareti"
    if baslik[0] in _KUCUK_HARFLER:
        return "kucuk_harf_baslangic"
    if not (baslik[0].isalnum() or baslik[0] == "("):
        return "noktalama_baslangic"
    return None


def maddeleri_ayristir(metin: str, satir_sayfa: list[int]) -> AyristirmaSonucu:
    satirlar = metin.split("\n")
    mevcut = numara.KOK
    basliklar: list[tuple[int, str, str]] = []  # satir_no, madde_no, baslik
    redler: list[RedKaydi] = []
    duzeltmeler: list[tuple[int, str, str]] = []

    for satir_no, satir in enumerate(satirlar):
        eslesme = ADAY_DESENI.match(satir)
        if not eslesme:
            continue

        aday, baslik = eslesme.group(1), eslesme.group(2).strip()
        gerekce = on_eleme(aday, baslik)
        if gerekce:
            redler.append(RedKaydi(satir_no, aday, gerekce, satir))
            continue

        if not basliklar:
            # Ilk kabul edilen baslik: KOK'a karsi sira dogrulamasi anlamsiz
            # (KOK gercek bir baslik degil, ust_madde_no zincirinin ortuk
            # kokudur) -- ilk baslik kosulsuz kabul edilir, sonrakiler ona
            # gore dogrulanir.
            kabul = aday
        elif numara.gecerli_baslik_mi(aday, mevcut):
            kabul = aday
        else:
            kabul = numara.duzelt(aday, mevcut)
            if kabul is None:
                redler.append(RedKaydi(satir_no, aday, "sira_disi", satir))
                continue
            duzeltmeler.append((satir_no, aday, kabul))

        onceki = next((i for i, (_, no, _) in enumerate(basliklar) if no == kabul), None)
        if onceki is not None:
            onceki_satir = basliklar[onceki][0]
            if satir_no - onceki_satir <= _STUB_ESIGI:
                # Onceki govdesiz eski basliktir; yerini bu alir.
                redler.append(
                    RedKaydi(onceki_satir, kabul, "tekrar_bos_govde", satirlar[onceki_satir])
                )
                basliklar[onceki] = (satir_no, kabul, baslik)
            else:
                redler.append(RedKaydi(satir_no, kabul, "tekrar", satir))
                continue
        else:
            basliklar.append((satir_no, kabul, baslik))

        mevcut = kabul

    # tekrar_bos_govde yer degistirmesi listeyi sirasiz birakabilir; govde
    # sinirlari satir sirasina bagli oldugu icin once siralanir.
    basliklar.sort(key=lambda x: x[0])
    maddeler = _maddeleri_kur(basliklar, satirlar, satir_sayfa)
    return AyristirmaSonucu(maddeler, redler, duzeltmeler)


def _maddeleri_kur(
    basliklar: list[tuple[int, str, str]],
    satirlar: list[str],
    satir_sayfa: list[int],
) -> list[Madde]:
    maddeler: list[Madde] = []
    for i, (satir_no, madde_no, baslik) in enumerate(basliklar):
        bitis = basliklar[i + 1][0] if i + 1 < len(basliklar) else len(satirlar)
        ham_metin = "\n".join(satirlar[satir_no:bitis]).strip()
        maddeler.append(
            Madde(
                madde_no=madde_no,
                baslik=baslik,
                ham_metin=ham_metin,
                ust_madde_no=numara.ust_madde_no(madde_no),
                seviye=numara.seviye(madde_no),
                sayfa=satir_sayfa[satir_no],
            )
        )
    return maddeler


def maddeleri_yaz(maddeler: list[Madde], yol: Path) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open("w", encoding="utf-8") as dosya:
        for madde in maddeler:
            dosya.write(json.dumps(madde.__dict__, ensure_ascii=False) + "\n")


def maddeleri_yukle(yol: Path) -> list[Madde]:
    with yol.open(encoding="utf-8") as dosya:
        return [Madde(**json.loads(satir)) for satir in dosya if satir.strip()]
