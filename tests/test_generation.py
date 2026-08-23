import httpx
import pytest

from sut_kg.generation import ExtractiveUretici, OllamaUretici, uretici_sec
from sut_kg.modeller import Baglam, Chunk, GetirilenChunk

BAGLAM = Baglam(
    getirilenler=[
        GetirilenChunk(
            chunk=Chunk("4.2.6.A-1#0", "Çocuk endokrinolojisi uzmanı izler.", 0, "4.2.6.A-1", "Çocuklarda somatropin"),
            skor=0.91,
        ),
        GetirilenChunk(chunk=Chunk("duz-42", "Serbest metin parçası.", 42), skor=0.77),
    ],
    metin="Birleştirilmiş bağlam metni.",
)


def test_extractive_madde_no_ve_skor_gosterir():
    cevap = ExtractiveUretici().uret("soru", BAGLAM)
    assert "4.2.6.A-1" in cevap
    assert "0.91" in cevap
    assert "Çocuk endokrinolojisi uzmanı izler." in cevap


def test_extractive_madde_nosuz_chunki_da_gosterir():
    cevap = ExtractiveUretici().uret("soru", BAGLAM)
    assert "duz-42" in cevap
    assert "Serbest metin parçası." in cevap


def test_ollama_prompt_baglami_ve_soruyu_icerir():
    uretici = OllamaUretici()
    prompt = uretici.prompt_kur("Rapor kim düzenler?", BAGLAM)
    assert "Birleştirilmiş bağlam metni." in prompt
    assert "Rapor kim düzenler?" in prompt
    assert "belirtilmemiş" in prompt.lower()


def test_ollama_erisilemezse_extractive_secilir(monkeypatch):
    monkeypatch.setattr(OllamaUretici, "erisilebilir", lambda self: False)
    assert uretici_sec("ollama").ad == "extractive"


def test_ollama_erisilebilirse_ollama_secilir(monkeypatch):
    monkeypatch.setattr(OllamaUretici, "erisilebilir", lambda self: True)
    assert uretici_sec("ollama").ad == "ollama"


def test_ollama_hata_verirse_anlasilir_mesaj(monkeypatch):
    def patlat(*args, **kwargs):
        raise httpx.ConnectError("baglanti yok")

    monkeypatch.setattr(httpx, "post", patlat)
    with pytest.raises(RuntimeError, match="Ollama"):
        OllamaUretici().uret("soru", BAGLAM)
