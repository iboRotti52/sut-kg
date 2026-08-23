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


def test_ollama_erisilemezse_extractive_secilir(monkeypatch, capsys):
    monkeypatch.setattr(OllamaUretici, "_durum_kontrol", lambda self: (False, "sunucu_kapali"))
    assert uretici_sec("ollama").ad == "extractive"
    captured = capsys.readouterr()
    assert "UYARI" in captured.out


def test_ollama_erisilebilirse_ollama_secilir(monkeypatch):
    monkeypatch.setattr(OllamaUretici, "erisilebilir", lambda self: True)
    assert uretici_sec("ollama").ad == "ollama"


def test_ollama_hata_verirse_anlasilir_mesaj(monkeypatch):
    def patlat(*args, **kwargs):
        raise httpx.ConnectError("baglanti yok")

    monkeypatch.setattr("sut_kg.generation.httpx.post", patlat)
    with pytest.raises(RuntimeError, match="Ollama"):
        OllamaUretici().uret("soru", BAGLAM)


# --- Bulgu 1 Regresyon Testleri: erisilebilir() model kontrolü ---


def test_ollama_sunucu_kapaliysa_erisilemezdir(monkeypatch):
    """Sunucu kapalı -> erisilebilir() False, uyarı 'sunucu başlat'"""
    def sunucu_kapalı(*args, **kwargs):
        raise httpx.ConnectError("baglanti yok")

    monkeypatch.setattr("sut_kg.generation.httpx.get", sunucu_kapalı)
    uretici = OllamaUretici()
    assert uretici.erisilebilir() is False


def test_ollama_model_yoksa_erisilemezdir(monkeypatch):
    """Sunucu açık ama model yok -> erisilebilir() False"""
    class MockResponse:
        status_code = 200
        def json(self):
            return {"models": [{"name": "qwen2.5:7b"}]}

    monkeypatch.setattr("sut_kg.generation.httpx.get", lambda *args, **kwargs: MockResponse())
    # Varsayılan model qwen3:8b, ama sunucu qwen2.5:7b döndürüyor
    uretici = OllamaUretici()
    assert uretici.erisilebilir() is False


def test_ollama_model_yüklüyse_erisilebilir(monkeypatch):
    """Sunucu açık ve model yüklü -> erisilebilir() True"""
    class MockResponse:
        status_code = 200
        def json(self):
            return {"models": [{"name": "qwen3:8b"}]}

    monkeypatch.setattr("sut_kg.generation.httpx.get", lambda *args, **kwargs: MockResponse())
    uretici = OllamaUretici()
    assert uretici.erisilebilir() is True


def test_uretici_sec_sunucu_kapaliysa_sunucu_baslatma_uyarisi(monkeypatch, capsys):
    """Sunucu kapalı -> uyarı 'ollama serve' içeriyor"""
    def sunucu_kapalı(*args, **kwargs):
        raise httpx.ConnectError("baglanti yok")

    monkeypatch.setattr("sut_kg.generation.httpx.get", sunucu_kapalı)
    assert uretici_sec("ollama").ad == "extractive"
    captured = capsys.readouterr()
    assert "ollama serve" in captured.out


def test_uretici_sec_model_eksikse_model_cekme_uyarisi(monkeypatch, capsys):
    """Model yok -> uyarı 'ollama pull' içeriyor"""
    class MockResponse:
        status_code = 200
        def json(self):
            return {"models": [{"name": "qwen2.5:7b"}]}

    monkeypatch.setattr("sut_kg.generation.httpx.get", lambda *args, **kwargs: MockResponse())
    # Varsayılan model qwen3:8b
    assert uretici_sec("ollama").ad == "extractive"
    captured = capsys.readouterr()
    assert "ollama pull" in captured.out


# --- Bulgu 2 Regresyon Testi: uret() yanit ayrislmasi ---


def test_ollama_yanit_geçersiz_json_ise_anlasilir_mesaj(monkeypatch):
    """200 döner ama JSON geçersiz -> RuntimeError anlaşılır mesaj"""
    class MockResponse:
        status_code = 200
        def raise_for_status(self):
            pass
        def json(self):
            raise ValueError("Invalid JSON")

    monkeypatch.setattr("sut_kg.generation.httpx.post", lambda *args, **kwargs: MockResponse())
    with pytest.raises(RuntimeError, match="yaniti bozuk"):
        OllamaUretici().uret("soru", BAGLAM)


def test_ollama_yanit_response_anahtari_yoksa_anlasilir_mesaj(monkeypatch):
    """200 döner, JSON geçerli ama 'response' anahtarı yok -> RuntimeError"""
    class MockResponse:
        status_code = 200
        def raise_for_status(self):
            pass
        def json(self):
            return {"model": "qwen3:8b", "created_at": "..."}

    monkeypatch.setattr("sut_kg.generation.httpx.post", lambda *args, **kwargs: MockResponse())
    with pytest.raises(RuntimeError, match="yaniti bozuk"):
        OllamaUretici().uret("soru", BAGLAM)


# --- Bulgu 3 Regresyon Testi: uretici_sec gecersiz ad ---


def test_uretici_sec_gecersiz_ad_valueerror_firlat():
    """Geçerli olmayan ad -> ValueError"""
    with pytest.raises(ValueError, match="Geçersiz uretici"):
        uretici_sec("olama")  # typo


def test_uretici_sec_extractive_gecerli():
    """extractive adı geçerli"""
    assert uretici_sec("extractive").ad == "extractive"


# --- Bulgu 4 Regresyon Testleri: _durum_kontrol() savunmalılık ---


def test_uretici_sec_bozuk_json_cizmemek(monkeypatch, capsys):
    """200 döner ama gövde geçersiz JSON -> extractive'e düşer, çökmez"""
    class MockResponse:
        status_code = 200
        def json(self):
            raise ValueError("Invalid JSON")

    monkeypatch.setattr("sut_kg.generation.httpx.get", lambda *args, **kwargs: MockResponse())
    # uretici_sec çökmeden extractive'e düşmeli
    assert uretici_sec("ollama").ad == "extractive"
    captured = capsys.readouterr()
    assert "UYARI" in captured.out


def test_uretici_sec_models_none_cizmemek(monkeypatch, capsys):
    """models=None -> extractive'e düşer, çökmez"""
    class MockResponse:
        status_code = 200
        def json(self):
            return {"models": None}

    monkeypatch.setattr("sut_kg.generation.httpx.get", lambda *args, **kwargs: MockResponse())
    # uretici_sec çökmeden extractive'e düşmeli
    assert uretici_sec("ollama").ad == "extractive"
    captured = capsys.readouterr()
    assert "UYARI" in captured.out


def test_uretici_sec_models_string_listesi_cizmemek(monkeypatch, capsys):
    """models=["qwen3:8b"] (dict yerine string) -> extractive'e düşer, çökmez"""
    class MockResponse:
        status_code = 200
        def json(self):
            return {"models": ["qwen3:8b"]}

    monkeypatch.setattr("sut_kg.generation.httpx.get", lambda *args, **kwargs: MockResponse())
    # uretici_sec çökmeden extractive'e düşmeli (string'e .get() çağrılamaz)
    assert uretici_sec("ollama").ad == "extractive"
    captured = capsys.readouterr()
    assert "UYARI" in captured.out


def test_uretici_sec_models_yok_cizmemek(monkeypatch, capsys):
    """models anahtarı yok -> extractive'e düşer, çökmez"""
    class MockResponse:
        status_code = 200
        def json(self):
            return {}

    monkeypatch.setattr("sut_kg.generation.httpx.get", lambda *args, **kwargs: MockResponse())
    # uretici_sec çökmeden extractive'e düşmeli
    assert uretici_sec("ollama").ad == "extractive"
    captured = capsys.readouterr()
    assert "UYARI" in captured.out


# --- Bulgu 5 Regresyon Testi: json() dict dönmeme garantisi yok ---


@pytest.mark.parametrize("json_body", [
    None,                    # JSON null
    ["qwen3:8b"],           # JSON dizisi
    "string-body",          # JSON string
    42,                     # JSON sayı
])
def test_uretici_sec_top_level_dict_olmayan_json_cizmemek(monkeypatch, capsys, json_body):
    """json() dict olmayan bir şey dönerse -> extractive'e düşer, çökmez"""
    class MockResponse:
        status_code = 200
        def json(self):
            return json_body

    monkeypatch.setattr("sut_kg.generation.httpx.get", lambda *args, **kwargs: MockResponse())
    # uretici_sec çökmeden extractive'e düşmeli
    assert uretici_sec("ollama").ad == "extractive"
    captured = capsys.readouterr()
    assert "UYARI" in captured.out
