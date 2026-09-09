"""CLI davranis testleri -- hata izolasyonu ve on kosul kontrolleri."""

import pytest
from typer.testing import CliRunner

from sut_kg.cli import app
from sut_kg.modeller import Baglam, Chunk, GetirilenChunk

runner = CliRunner()


class SahteGomucu:
    def soruyu_gom(self, soru):  # pragma: no cover - cagrilmiyor
        return [0.0]


def _baglam(chunk_id, madde_no=None, ata_zincirleri=None):
    return Baglam(
        getirilenler=[
            GetirilenChunk(chunk=Chunk(chunk_id, "parça metni", 0, madde_no), skor=0.9)
        ],
        metin="birleştirilmiş bağlam",
        ata_zincirleri=ata_zincirleri or {},
        graf_maddeleri=["4.2.6.A"] if madde_no else [],
        cypher_sorgusu="MATCH ... LIMIT $limit" if madde_no else None,
    )


class SahtePipeline:
    def __init__(self, mod):
        self.ad = mod

    def ara(self, soru, k=5, **kwargs):
        if self.ad == "duz":
            return _baglam("duz-42")
        return _baglam("4.2.6.A-1#0", "4.2.6.A-1", {"4.2.6.A-1": ["4.2.6.A", "4.2.6"]})


class PatlayanUretici:
    ad = "ollama"

    def uret(self, soru, baglam):
        raise RuntimeError("Ollama'ya erisilemedi: surec oldu")


@pytest.fixture
def sahte_ortam(monkeypatch):
    monkeypatch.setattr("sut_kg.embedding.Gomucu", SahteGomucu)
    monkeypatch.setattr("sut_kg.pipelines.fabrika.pipeline_kur", lambda mod, gomucu, ata_seviye=None: SahtePipeline(mod))
    monkeypatch.setattr("sut_kg.generation.uretici_sec", lambda ad: PatlayanUretici())


# --- Bulgu I6 Regresyon Testleri: uret() hata izolasyonu ---


def test_compare_uretim_hatasi_diger_modu_dusurmez(sahte_ortam):
    """Regresyon (I6): uret() try blogunun disindaydi; bir modun uretim hatasi
    tum compare'i cokertip zaten hesaplanmis diger sonucu da kaybediyordu."""
    sonuc = runner.invoke(app, ["compare", "test sorusu"])

    # Komut cokmemeli
    assert sonuc.exception is None, sonuc.exception
    # Her iki mod da denenmis olmali
    assert "MOD: duz" in sonuc.output
    assert "MOD: graph" in sonuc.output
    # Iki uretim hatasi da raporlanmis olmali
    assert sonuc.output.count("Uretim basarisiz") == 2


def test_compare_uretim_hatasinda_retrieval_sonucu_korunur(sahte_ortam):
    """Regresyon (I6): uretim patlasa bile hesaplanmis retrieval ciktisi basilir."""
    sonuc = runner.invoke(app, ["compare", "test sorusu"])

    assert "Bulunan maddeler" in sonuc.output
    assert "4.2.6.A-1" in sonuc.output
    assert "Text-to-Cypher ile eklenen maddeler" in sonuc.output
    assert "Uretilen Cypher" in sonuc.output


def test_ask_uretim_hatasinda_retrieval_sonucu_korunur(sahte_ortam):
    """Regresyon (I6): 'ask' de uretim hatasinda ham RuntimeError ile cokmez;
    anlasilir mesaj + getirilen parcalar + Exit(1)."""
    sonuc = runner.invoke(app, ["ask", "test sorusu", "--mod", "graph"])

    assert sonuc.exception is None or isinstance(sonuc.exception, SystemExit)
    assert sonuc.exit_code == 1
    assert "Uretim basarisiz" in sonuc.output
    assert "4.2.6.A-1" in sonuc.output


def test_ask_uretim_calisirsa_exit_kodu_sifir(monkeypatch):
    """Kontrol: uretim basariliysa 'ask' 0 ile cikar."""

    class CalisanUretici:
        ad = "extractive"

        def uret(self, soru, baglam):
            return "cevap metni"

    monkeypatch.setattr("sut_kg.embedding.Gomucu", SahteGomucu)
    monkeypatch.setattr(
        "sut_kg.pipelines.fabrika.pipeline_kur", lambda mod, gomucu, ata_seviye=None: SahtePipeline(mod)
    )
    monkeypatch.setattr("sut_kg.generation.uretici_sec", lambda ad: CalisanUretici())

    sonuc = runner.invoke(app, ["ask", "test sorusu", "--mod", "graph"])

    assert sonuc.exit_code == 0
    assert "cevap metni" in sonuc.output


# --- Bulgu I5 Regresyon Testi: eksik kaynak PDF ---


def test_parse_pdf_yoksa_anlasilir_mesajla_cikar(monkeypatch, tmp_path):
    """Regresyon (I5): PDF repoda yok; temiz klonda 'sut parse' ham
    FileNotFoundError yerine anlasilir bir mesajla Exit(1) vermeli."""
    monkeypatch.setattr("sut_kg.config.HAM_PDF", tmp_path / "yok" / "sgk.pdf")

    sonuc = runner.invoke(app, ["parse"])

    assert sonuc.exit_code == 1
    assert not isinstance(sonuc.exception, FileNotFoundError)
    assert "bulunamadi" in sonuc.output
    assert "sgk.pdf" in sonuc.output
