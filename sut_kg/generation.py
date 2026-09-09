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

    def _durum_kontrol(self) -> tuple[bool, str | None]:
        """Sunucu ve model durumunu kontrol et.

        Dönüş: (erisilebilir, sebep)
        - (True, None): sunucu açık, model yüklü
        - (False, "sunucu_kapali"): sunucu kapalı veya anormal
        - (False, "model_eksik"): sunucu açık ama model yüklü değil
        """
        try:
            yanit = httpx.get(f"{self.url}/api/tags", timeout=2.0)
            if yanit.status_code != 200:
                return False, "sunucu_kapali"

            # Modeller listesini ayrıştır ve yapılandırılan modeli ara
            try:
                veri = yanit.json()
            except ValueError:
                # Geçersiz JSON — sunucu kapalı/anormal
                return False, "sunucu_kapali"

            # Yanıt sözlük olmalı; değilse sunucu anormal
            if not isinstance(veri, dict):
                return False, "sunucu_kapali"

            # models anahtarı ve değeri savunmalı kontrol
            models = veri.get("models")
            if not isinstance(models, list):
                # models yoksa, None ise, veya list değilse
                return False, "sunucu_kapali"

            # Modeller listesini ayrıştır
            yüklü_modeller = set()
            for m in models:
                if isinstance(m, dict):
                    name = m.get("name")
                    if name:
                        yüklü_modeller.add(name)

            # Tam eşleşme: "qwen3:8b" tam olarak yüklü mü?
            if self.model in yüklü_modeller:
                return True, None

            # Etiketsiz eşleşme: "qwen3" adı "qwen3:latest" olarak yüklü mü?
            if ":" not in self.model:
                if f"{self.model}:latest" in yüklü_modeller:
                    return True, None

            return False, "model_eksik"
        except httpx.HTTPError:
            return False, "sunucu_kapali"

    def erisilebilir(self) -> bool:
        """Sunucu ayakta mı VE yapılandırılan model yüklü mü?"""
        erisilebilir, sebep = self._durum_kontrol()
        self._son_durum = (erisilebilir, sebep)
        return erisilebilir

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
            cevap = yanit.json()["response"].strip()
        except httpx.HTTPError as hata:
            raise RuntimeError(
                f"Ollama'ya erisilemedi ({self.url}): {hata}. "
                f"'ollama serve' calisiyor mu, '{self.model}' modeli indirilmis mi?"
            ) from hata
        except (ValueError, KeyError) as hata:
            raise RuntimeError(
                f"Ollama yaniti bozuk ({self.url}): {hata}. "
                f"Sunucu saglikli mi? Yanit JSON formatinda ve 'response' anahtarini iceriyor mu?"
            ) from hata
        return cevap


def uretici_sec(ad: str) -> Uretici:
    """Istenen ureticiyi sec. Ollama erisilemezse uyararak extractive'e duser.

    Geçersiz ad ValueError fırlat.
    """
    GECERLI_ADLAR = {"extractive", "ollama"}

    if ad not in GECERLI_ADLAR:
        raise ValueError(
            f"Geçersiz uretici adı '{ad}'. Geçerli adlar: {sorted(GECERLI_ADLAR)}"
        )

    if ad == "extractive":
        return ExtractiveUretici()

    # ad == "ollama"
    ollama = OllamaUretici()
    if ollama.erisilebilir():
        return ollama
    _, sebep = getattr(ollama, "_son_durum", (False, "sunucu_kapali"))

    # Erişilemezse, sebebe göre uyarı bas
    if sebep == "model_eksik":
        print(
            f"UYARI: Ollama sunucusu çalışıyor ama '{ollama.model}' modeli yüklü değil.\n"
            f"       Model indir: 'ollama pull {ollama.model}'\n"
            f"       Extractive uretici kullanilacak."
        )
    else:  # sunucu_kapali
        print(
            f"UYARI: Ollama erisilemiyor ({ollama.url}).\n"
            f"       Sunucu başlat: 'ollama serve'\n"
            f"       Extractive uretici kullanilacak."
        )

    return ExtractiveUretici()
