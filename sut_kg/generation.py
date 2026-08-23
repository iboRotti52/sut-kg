"""Uretim katmani -- retrieval'dan tamamen bagimsiz."""

import httpx

from sut_kg import config
from sut_kg.modeller import Baglam, Uretici

_SISTEM_TALIMATI = (
    "Sen SGK Sağlık Uygulama Tebliği (SUT) üzerine soruları yanıtlayan bir asistansın. "
    "YALNIZCA aşağıdaki bağlama dayanarak Türkçe cevap ver. "
    "Bağlamda cevap yoksa 'Verilen bağlamda belirtilmemiş.' de. "
    "Cevabında dayandığın madde numaralarını belirt."
)


class ExtractiveUretici:
    ad = "extractive"

    def uret(self, soru: str, baglam: Baglam) -> str:
        satirlar = [f"Soru: {soru}", "", f"Getirilen {len(baglam.getirilenler)} parça:", ""]
        for sira, getirilen in enumerate(baglam.getirilenler, start=1):
            etiket = getirilen.chunk.madde_no or getirilen.chunk.chunk_id
            satirlar.append(f"[{sira}] {etiket}  (skor {getirilen.skor:.2f})")
            satirlar.append(getirilen.chunk.metin)
            satirlar.append("")
        return "\n".join(satirlar).rstrip()


class OllamaUretici:
    ad = "ollama"

    def __init__(self, url: str = config.OLLAMA_URL, model: str = config.OLLAMA_MODEL) -> None:
        self.url = url.rstrip("/")
        self.model = model

    def erisilebilir(self) -> bool:
        try:
            yanit = httpx.get(f"{self.url}/api/tags", timeout=2.0)
            return yanit.status_code == 200
        except httpx.HTTPError:
            return False

    def prompt_kur(self, soru: str, baglam: Baglam) -> str:
        return (
            f"{_SISTEM_TALIMATI}\n\n"
            f"BAĞLAM:\n{baglam.metin}\n\n"
            f"SORU: {soru}\n\nCEVAP:"
        )

    def uret(self, soru: str, baglam: Baglam) -> str:
        try:
            yanit = httpx.post(
                f"{self.url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": self.prompt_kur(soru, baglam),
                    "stream": False,
                    "options": {"temperature": 0.1},
                },
                timeout=180.0,
            )
            yanit.raise_for_status()
        except httpx.HTTPError as hata:
            raise RuntimeError(
                f"Ollama'ya erisilemedi ({self.url}): {hata}. "
                f"'ollama serve' calisiyor mu, '{self.model}' modeli indirilmis mi?"
            ) from hata
        return yanit.json()["response"].strip()


def uretici_sec(ad: str) -> Uretici:
    """Ollama istendi ama erisilemiyorsa sessizce degil, uyararak extractive'e duser."""
    if ad != "ollama":
        return ExtractiveUretici()

    ollama = OllamaUretici()
    if ollama.erisilebilir():
        return ollama

    print(
        f"UYARI: Ollama erisilemiyor ({ollama.url}). Extractive uretici kullanilacak.\n"
        f"       Kurulum: 'ollama serve' ve 'ollama pull {ollama.model}'"
    )
    return ExtractiveUretici()
