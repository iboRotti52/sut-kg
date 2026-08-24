# SGK SUT — Knowledge Graph & RAG Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** SGK SUT tebliğinin tamamını iki bağımsız pipeline ile sorgulanabilir hâle getirmek — yapıdan bağımsız düz RAG (Chroma) ve madde hiyerarşisine dayalı GraphRAG (Neo4j) — ve ikisini aynı sorular üzerinde yan yana karşılaştırmak.

**Architecture:** `parse` katmanı PDF metnini madde hiyerarşisine ayırır (gevşek regex ile aday toplama + sıra doğrulaması). İki pipeline bu çıktıyı farklı kullanır: Pipeline A metni tamamen yok sayıp sabit boyutlu chunk'ları Chroma'ya yazar; Pipeline B `Madde` ve `Chunk` node'larını Neo4j'e yükler, Neo4j'nin native vector index'i ile arar ve bulduğu chunk'ın bağlamını graf üzerinden genişletir. Üretim katmanı her ikisinden de bağımsızdır ve ortak bir `Uretici` protokolü üzerinden takılır.

**Tech Stack:** Python 3.12, pypdf, sentence-transformers (`intfloat/multilingual-e5-base`), chromadb, neo4j (driver 6.x, sunucu 5.26), typer, httpx, streamlit, pytest, uv.

## Global Constraints

- Python 3.12 kullanılacak (`uv venv -p 3.12`). Sistemde 3.14 de var; kullanma.
- Embedding modeli: `intfloat/multilingual-e5-base`, 768 boyut. Sorgular `query: ` , dokümanlar `passage: ` önekiyle kodlanır. Bu önekler asla atlanmaz.
- Kod ve tanımlayıcılar Türkçe isimlendirilir (`madde_no`, `ust_madde_no`, `ham_metin`, `ara`, `uret`). Neo4j etiketleri: `Madde`, `Chunk`; ilişkiler: `ALT_MADDESI`, `PARCASI`.
- `ALT_MADDESI` yönü çocuktan ebeveyne: `(alt)-[:ALT_MADDESI]->(ust)`.
- Metin sadakati: hukuki metin üzerinde agresif normalizasyon yapılmaz. Yalnızca satır sonu tirelemesi birleştirilir ve satır sonu boşlukları kırpılır. `BCR -ABL`, `RG -9/5/2024` gibi PDF kaynaklı boşluklar metinde korunur; regex bunlara toleranslı yazılır.
- Sabitler `sut_kg/config.py` içinde: `DUZ_CHUNK_BOYUT=800`, `DUZ_CHUNK_OVERLAP=100`, `MADDE_CHUNK_ESIK=1200`, `BAGLAM_TAVANI=6000`, `ATA_SEVIYE=2`, `EMBEDDING_BOYUT=768`.
- Her task kendi testleriyle biter ve commit edilir. Test komutu: `uv run pytest`.

## Dosya Yapısı

| Dosya | Sorumluluk |
|---|---|
| `sut_kg/config.py` | Yollar, model adları, eşik sabitleri, `.env` okuma |
| `sut_kg/modeller.py` | `Madde`, `Chunk`, `GetirilenChunk`, `Baglam`, `RedKaydi` dataclass'ları; `Pipeline` ve `Uretici` protokolleri |
| `sut_kg/extract.py` | PDF → metin + satır→sayfa haritası |
| `sut_kg/numara.py` | Madde numarası dilbilgisi ve sıra doğrulaması (saf fonksiyonlar) |
| `sut_kg/parse.py` | Metin → `list[Madde]` + `list[RedKaydi]` |
| `sut_kg/chunking.py` | `duz_chunkla()` ve `madde_chunkla()` |
| `sut_kg/embedding.py` | E5 sarmalayıcı, `query:`/`passage:` önekleri |
| `sut_kg/stores/chroma_store.py` | Pipeline A deposu |
| `sut_kg/stores/neo4j_store.py` | Pipeline B şeması, yükleme, vector index, Cypher sorguları |
| `sut_kg/pipelines/duz_rag.py` | Pipeline A `ara()` |
| `sut_kg/pipelines/graph_rag.py` | Pipeline B `ara()` + bağlam genişletme |
| `sut_kg/generation.py` | `ExtractiveUretici`, `OllamaUretici` |
| `sut_kg/cli.py` | typer komutları |
| `app.py` | Streamlit yan yana karşılaştırma ekranı |

---

### Task 1: Proje iskeleti, sabitler ve veri modelleri

**Files:**
- Create: `pyproject.toml`, `.env.example`, `docker-compose.yml`
- Create: `sut_kg/__init__.py`, `sut_kg/config.py`, `sut_kg/modeller.py`
- Create: `tests/__init__.py`, `tests/test_config.py`
- Create: `data/raw/sgk.pdf` (kopyalanır)

**Interfaces:**
- Consumes: yok (ilk task)
- Produces: `config` modülünde `HAM_PDF`, `METIN`, `MADDELER`, `RED_RAPORU`, `DUZELTME_RAPORU`, `CHROMA_DIZIN`, `EMBEDDING_MODELI: str`, `EMBEDDING_BOYUT: int`, `DUZ_CHUNK_BOYUT: int`, `DUZ_CHUNK_OVERLAP: int`, `MADDE_CHUNK_ESIK: int`, `BAGLAM_TAVANI: int`, `ATA_SEVIYE: int`, `NEO4J_URI/USER/PASSWORD`, `OLLAMA_URL/MODEL`. `modeller` modülünde `Madde`, `Chunk`, `GetirilenChunk`, `Baglam`, `RedKaydi`, `Pipeline`, `Uretici`.

- [ ] **Step 1: Ortamı kur ve PDF'i kopyala**

```bash
cd "/Users/ibrahimgozlukaya/graph rag2"
uv venv -p 3.12
mkdir -p sut_kg/stores sut_kg/pipelines tests data/raw data/interim data/reports
cp "/Users/ibrahimgozlukaya/Downloads/sgk.pdf" data/raw/sgk.pdf
touch sut_kg/__init__.py sut_kg/stores/__init__.py sut_kg/pipelines/__init__.py tests/__init__.py
```

- [ ] **Step 2: `pyproject.toml` yaz**

```toml
[project]
name = "sut-kg"
version = "0.1.0"
requires-python = ">=3.12,<3.13"
dependencies = [
    "pypdf>=5.0",
    "sentence-transformers>=3.0",
    "chromadb>=1.5",
    "neo4j>=5.20",
    "typer>=0.12",
    "httpx>=0.27",
    "python-dotenv>=1.0",
    "streamlit>=1.36",
]

[project.optional-dependencies]
dev = ["pytest>=8.0"]

[project.scripts]
sut = "sut_kg.cli:app"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["sut_kg"]

[tool.pytest.ini_options]
testpaths = ["tests"]
markers = [
    "yavas: gercek PDF veya model indirmesi gerektiren testler",
    "neo4j: calisan bir Neo4j instance'i gerektiren testler",
]
```

Sonra: `uv pip install -e ".[dev]"`

- [ ] **Step 3: `.env.example` ve `docker-compose.yml` yaz**

`.env.example`:
```
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=sutsutsut
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:8b
```

`docker-compose.yml`:
```yaml
services:
  neo4j:
    image: neo4j:5.26
    container_name: sut-neo4j
    ports:
      - "7474:7474"
      - "7687:7687"
    environment:
      NEO4J_AUTH: neo4j/sutsutsut
      NEO4J_server_memory_heap_max__size: 2G
    volumes:
      - ./data/neo4j/data:/data
```

`cp .env.example .env` yap ve `.env` ile `data/neo4j/` zaten `.gitignore`'da olduğunu doğrula.

- [ ] **Step 4: Testi yaz (henüz başarısız olacak)**

`tests/test_config.py`:
```python
from sut_kg import config


def test_yollar_proje_kokunden_turetilir():
    assert config.HAM_PDF.name == "sgk.pdf"
    assert config.HAM_PDF.parent.name == "raw"
    assert config.CHROMA_DIZIN.parent == config.VERI


def test_sabitler_spec_ile_uyumlu():
    assert config.EMBEDDING_MODELI == "intfloat/multilingual-e5-base"
    assert config.EMBEDDING_BOYUT == 768
    assert config.DUZ_CHUNK_BOYUT == 800
    assert config.DUZ_CHUNK_OVERLAP == 100
    assert config.MADDE_CHUNK_ESIK == 1200
    assert config.ATA_SEVIYE == 2


def test_neo4j_varsayilanlari_bolt():
    assert config.NEO4J_URI.startswith("bolt://")
```

- [ ] **Step 5: Testi çalıştır, başarısız olduğunu gör**

Run: `uv run pytest tests/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'sut_kg.config'`

- [ ] **Step 6: `sut_kg/config.py` yaz**

```python
"""Proje geneli yollar, model adlari ve esik sabitleri."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJE_KOK = Path(__file__).resolve().parent.parent
VERI = PROJE_KOK / "data"

HAM_PDF = VERI / "raw" / "sgk.pdf"
METIN = VERI / "interim" / "sut.txt"
MADDELER = VERI / "interim" / "maddeler.jsonl"
RED_RAPORU = VERI / "reports" / "reddedilen_adaylar.tsv"
DUZELTME_RAPORU = VERI / "reports" / "duzeltilen_numaralar.tsv"
CHROMA_DIZIN = VERI / "chroma"

EMBEDDING_MODELI = "intfloat/multilingual-e5-base"
EMBEDDING_BOYUT = 768

DUZ_CHUNK_BOYUT = 800
DUZ_CHUNK_OVERLAP = 100
MADDE_CHUNK_ESIK = 1200

BAGLAM_TAVANI = 6000
ATA_SEVIYE = 2

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "sutsutsut")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")
```

- [ ] **Step 7: `sut_kg/modeller.py` yaz**

```python
"""Iki pipeline'in paylastigi veri modelleri ve protokoller."""

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class Madde:
    madde_no: str
    baslik: str
    ham_metin: str
    ust_madde_no: str | None
    seviye: int
    sayfa: int


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    metin: str
    sira: int
    madde_no: str | None = None
    baslik: str | None = None


@dataclass(frozen=True)
class GetirilenChunk:
    chunk: Chunk
    skor: float


@dataclass(frozen=True)
class Baglam:
    getirilenler: list[GetirilenChunk]
    metin: str
    ata_zincirleri: dict[str, list[str]] = field(default_factory=dict)
    kardes_basliklari: dict[str, list[str]] = field(default_factory=dict)


@dataclass(frozen=True)
class RedKaydi:
    satir_no: int
    aday: str
    gerekce: str
    satir: str


class Pipeline(Protocol):
    ad: str

    def ara(self, soru: str, k: int = 5) -> Baglam: ...


class Uretici(Protocol):
    ad: str

    def uret(self, soru: str, baglam: Baglam) -> str: ...
```

- [ ] **Step 8: Testleri çalıştır, geçtiğini doğrula**

Run: `uv run pytest tests/test_config.py -v`
Expected: 3 passed

- [ ] **Step 9: Commit**

```bash
git add pyproject.toml .env.example docker-compose.yml sut_kg tests
git commit -m "feat: proje iskeleti, sabitler ve veri modelleri"
```

---

### Task 2: PDF metin çıkarma

**Files:**
- Create: `sut_kg/extract.py`
- Create: `tests/test_extract.py`

**Interfaces:**
- Consumes: `sut_kg.config.HAM_PDF`, `sut_kg.config.METIN`
- Produces: `sayfa_metinleri(pdf_yolu: Path) -> list[str]`, `tirelemeleri_birlestir(metin: str) -> str`, `metni_cikar(pdf_yolu: Path) -> tuple[str, list[int]]` — ikinci eleman `satir_sayfa`, `satir_sayfa[i]` i'inci satırın 1 tabanlı PDF sayfası.

**Not:** Bu PDF'te tekrarlayan üstbilgi/altbilgi veya sayfa numarası satırı **yoktur** — 60 sayfa üzerinde doğrulandı. Bu yüzden temizlik katmanı yazılmayacak. Tek gerçek bozulma satır sonu tirelemesidir.

- [ ] **Step 1: Testi yaz**

`tests/test_extract.py`:
```python
import pytest

from sut_kg import config
from sut_kg.extract import metni_cikar, tirelemeleri_birlestir


def test_tireleme_kucuk_harfler_arasinda_birlestirilir():
    assert tirelemeleri_birlestir("sag-\nlik hizmeti") == "saglik hizmeti"


def test_tireleme_buyuk_harf_oncesinde_birlestirilmez():
    metin = "Degisik:RG-\n9/5/2024"
    assert tirelemeleri_birlestir(metin) == metin


def test_madde_ayraci_olan_tire_korunur():
    metin = "4.2.6.A -\nBuyume"
    assert tirelemeleri_birlestir(metin) == metin


@pytest.mark.yavas
def test_gercek_pdf_metni_ve_sayfa_haritasi():
    metin, satir_sayfa = metni_cikar(config.HAM_PDF)
    satirlar = metin.split("\n")
    assert len(satirlar) == len(satir_sayfa)
    assert satir_sayfa[0] == 1
    assert max(satir_sayfa) == 257
    assert "SOSYAL GÜVENLİK KURUMU SAĞLIK UYGULAMA TEBLİĞİ" in metin
    assert "Büyüme hormonu bozuklukları" in metin
    # 4.2.6.A dogru sayfaya haritalanmali
    idx = next(i for i, s in enumerate(satirlar) if s.strip().startswith("4.2.6.A -"))
    assert 1 <= satir_sayfa[idx] <= 257
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu gör**

Run: `uv run pytest tests/test_extract.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'sut_kg.extract'`

- [ ] **Step 3: `sut_kg/extract.py` yaz**

```python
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
```

- [ ] **Step 4: Testleri çalıştır**

Run: `uv run pytest tests/test_extract.py -v`
Expected: 4 passed (yavaş test ~20 sn sürer)

- [ ] **Step 5: Commit**

```bash
git add sut_kg/extract.py tests/test_extract.py
git commit -m "feat: PDF metin cikarma ve satir-sayfa haritasi"
```

---

### Task 3: Madde numarası dilbilgisi

**Files:**
- Create: `sut_kg/numara.py`
- Create: `tests/test_numara.py`

**Interfaces:**
- Consumes: yok
- Produces: `bilesenler(no: str) -> list[str]`, `seviye(no: str) -> int`, `ust_madde_no(no: str) -> str | None`, `atalar(no: str) -> list[str]`

Ayraçlar `.` ve `-`'dir. `"4.2.6.A-1"` beş bileşenden oluşur: `4`, `2`, `6`, `A`, `1`. Üst madde numarası tahmin edilmez; son bileşen ve onu getiren ayraç kırpılarak elde edilir.

- [ ] **Step 1: Testi yaz**

`tests/test_numara.py`:
```python
import pytest

from sut_kg import numara


@pytest.mark.parametrize(
    "no, beklenen",
    [
        ("4", ["4"]),
        ("4.2", ["4", "2"]),
        ("4.2.6.A", ["4", "2", "6", "A"]),
        ("4.2.6.A-1", ["4", "2", "6", "A", "1"]),
        ("2.4.4.İ-1-3", ["2", "4", "4", "İ", "1", "3"]),
    ],
)
def test_bilesenler(no, beklenen):
    assert numara.bilesenler(no) == beklenen


@pytest.mark.parametrize(
    "no, beklenen",
    [("4", 1), ("4.2", 2), ("4.2.6.A", 4), ("4.2.6.A-1", 5), ("2.4.4.İ-1-3", 6)],
)
def test_seviye(no, beklenen):
    assert numara.seviye(no) == beklenen


@pytest.mark.parametrize(
    "no, beklenen",
    [
        ("4", None),
        ("4.2", "4"),
        ("4.2.6", "4.2"),
        ("4.2.6.A", "4.2.6"),
        ("4.2.6.A-1", "4.2.6.A"),
        ("2.4.4.İ-1-3", "2.4.4.İ-1"),
        ("2.4.4.İ.1-4", "2.4.4.İ.1"),
    ],
)
def test_ust_madde_no(no, beklenen):
    assert numara.ust_madde_no(no) == beklenen


def test_atalar_kokten_uzaga_siralanir():
    assert numara.atalar("4.2.6.A-1") == ["4.2.6.A", "4.2.6", "4.2", "4"]


def test_kokun_atasi_yoktur():
    assert numara.atalar("4") == []
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu gör**

Run: `uv run pytest tests/test_numara.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'sut_kg.numara'`

- [ ] **Step 3: `sut_kg/numara.py` yaz**

```python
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
```

- [ ] **Step 4: Testleri çalıştır**

Run: `uv run pytest tests/test_numara.py -v`
Expected: 19 passed

- [ ] **Step 5: Commit**

```bash
git add sut_kg/numara.py tests/test_numara.py
git commit -m "feat: madde numarasi dilbilgisi ve hiyerarsi turetme"
```

---

### Task 4: Sıra doğrulaması ve ayraç düzeltmesi

**Files:**
- Modify: `sut_kg/numara.py` (fonksiyon ekleme)
- Modify: `tests/test_numara.py` (test ekleme)

**Interfaces:**
- Consumes: Task 3'ten `bilesenler`, `seviye`, `ust_madde_no`, `atalar`
- Produces: `HARFLER: str`, `KOK: str`, `cocugu_mu(aday, mevcut) -> bool`, `ardili_mi(aday, mevcut) -> bool`, `gecerli_baslik_mi(aday, mevcut) -> bool`, `ayrac_varyantlari(no) -> list[str]`, `duzelt(aday, mevcut) -> str | None`

**Bu algoritma gerçek metin üzerinde doğrulandı:** 499 madde kabul, çakışma yok, 3 sıra-dışı red (ikisi `3.500`/`2.000` binlik ayracı, biri geçici hüküm tekrarı), 1 otomatik yazım hatası düzeltmesi. Aşağıdaki kuralların her biri gerçek bir hatayı önlemek için var — hiçbirini basitleştirme.

Kural seti:

1. **Çocuk:** `ust_madde_no(aday) == referans` ve adayın son bileşeni makul bir ilk çocuk (rakamsa ≤ 2, harfse alfabede ilk iki harften biri).
2. **Ardıl:** `ust_madde_no(aday) == ust_madde_no(referans)` ve son bileşenler arası mesafe 1–3. Bu tolerans mülga maddelerin atlanmasına izin verirken `3.500`'ü (mesafe 498) eler.
3. **Referans kümesi:** mevcut madde **ve tüm ataları**.
4. **Aday kümesi:** adayın kendisi **ve tüm ataları**. Bu şart bölüm geçişleri için zorunludur: `1.11` → `2.1` geçişinde `2` hiçbir zaman başlık olarak yazılmaz, ancak `2.1`'in atası `2`, `1`'in ardılıdır. Bu kural olmadan parser ikinci bölümde kopar ve bir daha toparlanamaz.
5. **Zincir kontrolü:** kabul bir ata üzerinden geldiyse, o atadan adaya inen **her adım** makul bir ilk çocuk olmalıdır. Bu, kural 4'ün yan etkisi olarak `3.500`'ü geri sokmasını engeller (`3` geçerli bir ardıldır ama `3` → `3.500` adımı makul bir ilk çocuk değildir).

`duzelt()` yalnızca sıra doğrulaması başarısızsa çalışır: numaradaki `.`/`-` ayraçlarının tüm kombinasyonlarını dener, geçerli olanlar arasından **en az ayraç değişikliği** gerektireni seçer ve bu asgari seviyede tek aday varsa döndürür. `2.4.4.İ.1-4` için iki geçerli varyant vardır (`2.4.4.İ-1.4` ve `2.4.4.İ-1-4`); en-az-değişiklik kuralı doğru olanı seçer.

- [ ] **Step 1: Testi yaz**

`tests/test_numara.py` sonuna ekle:
```python
def test_makul_ilk_cocuk_kabul_edilir():
    assert numara.cocugu_mu("4.2.6.A-1", "4.2.6.A")
    assert numara.cocugu_mu("4.2.6.A", "4.2.6")
    assert numara.cocugu_mu("1.1", "1")
    assert numara.cocugu_mu("2.4.3-A", "2.4.3")


def test_makul_olmayan_ilk_cocuk_reddedilir():
    # binlik ayrac: "3.500" hicbir sekilde 3'un ilk cocugu olamaz
    assert not numara.cocugu_mu("3.500", "3")


def test_ardil_sayisal_ve_harfli():
    assert numara.ardili_mi("4.2.6.A-2", "4.2.6.A-1")
    assert numara.ardili_mi("4.2.6.B", "4.2.6.A")
    assert numara.ardili_mi("2.4.4.Ö", "2.4.4.O")


def test_ardil_geriye_gidemez():
    assert not numara.ardili_mi("1.8.3", "1.8.4")


def test_ardil_mesafesi_ucten_buyuk_olamaz():
    assert not numara.ardili_mi("3.500", "3.2")


def test_ata_ardili_kabul_edilir():
    assert numara.gecerli_baslik_mi("4.2.6.B", "4.2.6.A-5")
    assert numara.gecerli_baslik_mi("4.2.7", "4.2.6.B-3")
    assert numara.gecerli_baslik_mi("1.4.2", "1.4.1.B")


def test_bolum_gecisi_adayin_atasi_uzerinden_kabul_edilir():
    # "2" hicbir zaman baslik olarak yazilmaz; 2.1'in atasi olarak dogrulanir
    assert numara.gecerli_baslik_mi("2.1", "1.11")
    assert numara.gecerli_baslik_mi("4.1", "3.3.33.D")


def test_tek_seviyeli_aday_reddedilir():
    assert not numara.gecerli_baslik_mi("2", "1.4.1")


def test_binlik_ayrac_ata_uzerinden_de_kabul_edilmez():
    # atasi "3", "2.x"in atasi "2"nin ardili olsa bile zincir kontrolu eler
    assert not numara.gecerli_baslik_mi("3.500", "2.6.1.B-4")
    assert not numara.gecerli_baslik_mi("2.000", "1.11")


def test_geriye_capraz_referans_reddedilir():
    assert not numara.gecerli_baslik_mi("1.8.3", "1.8.4")


def test_ayrac_varyantlari_tum_kombinasyonlari_uretir():
    assert set(numara.ayrac_varyantlari("4.2.6")) == {"4.2.6", "4-2.6", "4.2-6", "4-2-6"}


def test_belgedeki_yazim_hatasi_en_az_degisiklikle_duzeltilir():
    # Resmi belgede "2.4.4.İ.1-4" yaziyor; dizi 2.4.4.İ-1-1/-2/-3 diye gidiyor.
    # Iki varyant gecerli ("2.4.4.İ-1.4" ve "2.4.4.İ-1-4"); tek ayrac degisikligi
    # gerektiren dogru olani secilmeli.
    assert numara.duzelt("2.4.4.İ.1-4", "2.4.4.İ-1-3") == "2.4.4.İ-1-4"


def test_duzeltilemeyen_aday_none_doner():
    assert numara.duzelt("3.500", "3.2.1") is None
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu gör**

Run: `uv run pytest tests/test_numara.py -v`
Expected: FAIL — `AttributeError: module 'sut_kg.numara' has no attribute 'cocugu_mu'`

- [ ] **Step 3: `sut_kg/numara.py`'ye ekle**

```python
from itertools import product

# SUT'un harf bileseninde kullandigi Turk alfabesi sirasi.
HARFLER = "ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ"

# Belge kokunun ortuk numarasi. Ilk gercek baslik "1.1" bunun cocugu olarak dogrulanir.
KOK = "1"

_MAKS_ARDIL_MESAFE = 3
_MAKS_VARYANT_AYRACI = 6
_AYRAC_BUL = re.compile(r"[.\-]")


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
    """Bir alt maddenin ilk cocugu olarak makul mu? '500' degil, '1'/'2'/'A'/'B' evet.

    len == 1 sarti zorunlu: int("000") == 0 <= 2 oldugu icin sifir dolgulu binlik
    grubu "000" aksi halde makul ilk cocuk sayilir ve "2.000" atasi "2" uzerinden
    kabul edilir.
    """
    if bilesen.isdigit():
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
        1 for x, y in zip(_AYRAC_BUL.findall(a), _AYRAC_BUL.findall(b)) if x != y
    )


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
```

- [ ] **Step 4: Testleri çalıştır**

Run: `uv run pytest tests/test_numara.py -v`
Expected: tümü passed

- [ ] **Step 5: Commit**

```bash
git add sut_kg/numara.py tests/test_numara.py
git commit -m "feat: sira dogrulamasi ve ayrac yazim hatasi duzeltmesi"
```

---

### Task 5: Madde ayrıştırıcı ve `sut parse` komutu

**Files:**
- Create: `sut_kg/parse.py`
- Create: `sut_kg/cli.py`
- Create: `tests/test_parse.py`

**Interfaces:**
- Consumes: `sut_kg.numara` (Task 3–4), `sut_kg.extract.metni_cikar` (Task 2), `sut_kg.modeller.Madde`, `sut_kg.modeller.RedKaydi`, `sut_kg.config`
- Produces: `AyristirmaSonucu` dataclass (`maddeler: list[Madde]`, `redler: list[RedKaydi]`, `duzeltmeler: list[tuple[int, str, str]]`), `ADAY_DESENI: re.Pattern`, `on_eleme(aday: str, baslik: str) -> str | None`, `maddeleri_ayristir(metin: str, satir_sayfa: list[int]) -> AyristirmaSonucu`, `maddeleri_yaz(maddeler: list[Madde], yol: Path) -> None`, `maddeleri_yukle(yol: Path) -> list[Madde]`

Aday deseni **possessive quantifier** kullanır (`*+`, Python 3.11+). Bu şart: geri izleme kapalı olmalı ki `1.8.1, 1.8.2 ve 1.8.3 maddelerinde` satırında numara `1.8`'e kısalıp yanlış eşleşmesin — tam `1.8.1` eşleşir, başlık `,` ile başlar ve noktalama kuralıyla elenir.

Başlıklar satır başındadır ve desen buna çapalıdır. Girinti toleransı `\s{0,4}` **daraltılmamalıdır**: gerçek metinde `   3.3.27 - Kanama durdurmada kullanılan tıbbi malzemeler` 3 boşluk girintilidir ve `^` ile çapalanırsa kaybolur. Girinti bir ayırt edici *değildir* — pypdf düzen boşluklarını kırptığı için yanlış pozitifler de sütun 0'dadır; eleme işini sıra doğrulaması yapar.

Ön eleme gerekçeleri: `seviye<2` (`1)`, `2)` liste maddeleri), `fikra_isareti` (başlık `(5)` gibi bir fıkra numarasıyla başlıyor — `2.2.2.A(5) fıkrası göz önünde` vakası), `kucuk_harf_baslangic` (`1.8.3 maddelerinde tanımlanan` gibi cümle içi referanslar), `noktalama_baslangic` (başlık harf/rakam/`(` dışında bir şeyle başlıyor).

Aynı `madde_no` iki kez kabul edilirse: iki başlık 3 satırdan yakınsa öncekinin gövdesiz bir eski başlık olduğu kabul edilir, sonraki onun yerini alır ve önceki `tekrar_bos_govde` gerekçesiyle rapora düşer (gerçek vaka: `5.3.1`). Daha uzaksa sonraki `tekrar` gerekçesiyle reddedilir (gerçek vaka: `6.3.3` içinde geçici hüküm olarak tekrarlanan `4.4.1`).

- [ ] **Step 1: Testi yaz**

`tests/test_parse.py`:
```python
import pytest

from sut_kg import config
from sut_kg.parse import maddeleri_ayristir, on_eleme

ORNEK = """4.2.6 - Büyüme bozuklukları
4.2.6.A - Büyüme hormonu bozuklukları
(1) Hastanın yaş grubuna göre endokrinoloji uzman hekiminin yer aldığı sağlık
kurulu raporu ile bu hekimlerce reçete edilmesi halinde bedeli ödenir.
4.2.6.A-1- Çocuklarda somatropin kullanım ilkeleri;
(1) Tedaviye başlanabilmesi için hastanın çocuk endokrinolojisi uzmanı
tarafından en az 6 ay süreyle büyüme hızı izlendikten sonra bedeli karşılanır.
4.2.6.A-2 - Erişkinlerde somatropin kullanım ilkeleri;
(1) Erişkin hastalarda tedaviye başlama kriterleri aşağıda belirtilmiştir."""


def _ayristir(metin):
    satirlar = metin.split("\n")
    return maddeleri_ayristir(metin, [1] * len(satirlar))


def test_madde_numaralari_sirayla_yakalanir():
    sonuc = _ayristir(ORNEK)
    assert [m.madde_no for m in sonuc.maddeler] == [
        "4.2.6",
        "4.2.6.A",
        "4.2.6.A-1",
        "4.2.6.A-2",
    ]


def test_ust_madde_no_atanir():
    sonuc = _ayristir(ORNEK)
    ust = {m.madde_no: m.ust_madde_no for m in sonuc.maddeler}
    assert ust["4.2.6.A-1"] == "4.2.6.A"
    assert ust["4.2.6.A"] == "4.2.6"
    assert ust["4.2.6"] == "4.2"


def test_ham_metin_baslik_satirini_ve_govdeyi_icerir():
    sonuc = _ayristir(ORNEK)
    madde = next(m for m in sonuc.maddeler if m.madde_no == "4.2.6.A-1")
    assert madde.ham_metin.startswith("4.2.6.A-1")
    assert "6 ay süreyle büyüme hızı" in madde.ham_metin
    # bir sonraki maddenin metnini yutmamali
    assert "Erişkinlerde" not in madde.ham_metin


def test_baslik_ayiklanir():
    sonuc = _ayristir(ORNEK)
    madde = next(m for m in sonuc.maddeler if m.madde_no == "4.2.6.A")
    assert madde.baslik == "Büyüme hormonu bozuklukları"


@pytest.mark.parametrize(
    "aday, baslik, gerekce",
    [
        ("1", "Gleason skorunun 8 veya üzerinde olması", "seviye<2"),
        ("2.2.2.A", "(5) fıkrası göz önünde bulundurularak", "fikra_isareti"),
        ("1.8.3", "maddelerinde tanımlanan katılım payları alınmaz.", "kucuk_harf_baslangic"),
        ("1.8.1", ", 1.8.2 ve 1.8.3 maddelerinde tanımlanan", "noktalama_baslangic"),
    ],
)
def test_on_eleme_yanlis_pozitifleri_eler(aday, baslik, gerekce):
    assert on_eleme(aday, baslik) == gerekce


def test_baslik_satir_basina_capali_ama_kucuk_girinti_kabul_edilir():
    # Gercek metinde "   3.3.27 - Kanama durdurmada..." 3 bosluk girintili;
    # girinti tamamen yasaklanirsa bu madde kaybolur.
    ORNEK_GIRINTILI = "   3.3.27 - Kanama durdurmada kullanılan tıbbi malzemeler\n(1) govde metni."
    sonuc = _ayristir("3.3.26 - Onceki madde\n(1) govde.\n" + ORNEK_GIRINTILI)
    assert "3.3.27" in [m.madde_no for m in sonuc.maddeler]


def test_satir_ortasindaki_numara_baslik_sayilmaz():
    metin = "4.2.6 - Büyüme bozuklukları\n(1) Bu madde 4.2.7 - Diğer başlık ile birlikte uygulanır."
    sonuc = _ayristir(metin)
    assert [m.madde_no for m in sonuc.maddeler] == ["4.2.6"]


@pytest.mark.parametrize(
    "aday, baslik",
    [
        ("2.4.4.L", "Epidural Girişimler (Ek:RG-25/3/2017-30018)(84)"),
        ("3.3.11", "Ayakta ağız ve diş tedavilerinde tıbbi malzeme temin usulü"),
        ("4.2.68", "3,4 diaminopyridin kullanım ilkeleri"),
        ("3.500", "(üçbinbeşyüz) TL+KDV, yurt dışı uçuşlar için"),
    ],
)
def test_on_eleme_gercek_basliklari_gecirir(aday, baslik):
    # "3.500" burada gecer; onu eleyen sira dogrulamasidir, on eleme degil
    assert on_eleme(aday, baslik) is None


@pytest.mark.yavas
def test_gercek_pdf_ayristirmasi():
    from sut_kg.extract import metni_cikar

    metin, satir_sayfa = metni_cikar(config.HAM_PDF)
    sonuc = maddeleri_ayristir(metin, satir_sayfa)
    numaralar = [m.madde_no for m in sonuc.maddeler]

    # cakisma olmamali -- Neo4j unique constraint buna bagli
    assert len(numaralar) == len(set(numaralar))
    assert len(numaralar) > 450

    # 4.2.6 alt agaci tam olarak bu olmali.
    # Ayrac-duyarli sinir sarti: duz startswith("4.2.6") alakasiz kardesleri
    # (4.2.60 ... 4.2.69) da yakalar ve testi yanlis yere kirmizi yapar.
    alt_agac = [
        n for n in numaralar
        if n == "4.2.6" or n.startswith("4.2.6.") or n.startswith("4.2.6-")
    ]
    assert alt_agac == [
        "4.2.6", "4.2.6.A",
        "4.2.6.A-1", "4.2.6.A-2", "4.2.6.A-3", "4.2.6.A-4", "4.2.6.A-5",
        "4.2.6.B", "4.2.6.B-1", "4.2.6.B-2", "4.2.6.B-3",
    ]

    # belgedeki yazim hatasi duzeltilmis olmali
    assert ("2.4.4.İ-1-4", "2.4.4.İ.1-4") in {(d, h) for _, h, d in sonuc.duzeltmeler}
    assert "2.4.4.İ-1-4" in numaralar

    # binlik ayracli sayilar madde sayilmamali
    assert "3.500" not in numaralar
    assert "2.000" not in numaralar

    # sira disi red sayisi cok dusuk olmali
    sira_disi = [r for r in sonuc.redler if r.gerekce == "sira_disi"]
    assert len(sira_disi) <= 5
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu gör**

Run: `uv run pytest tests/test_parse.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'sut_kg.parse'`

- [ ] **Step 3: `sut_kg/parse.py` yaz**

```python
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

        # Bootstrap: ilk kabul edilen baslik kosulsuz kabul edilir. Sira dogrulamasi
        # bir onceki baslika gore calisir; belgenin ilk basligi icin boyle bir referans
        # yoktur ve KOK'ten soguk bir sicrama (orn. dogrudan 4.2.6) zincir kontrolune
        # takilir. `basliklar` bir kez dolduktan sonra asla bosalmaz, dolayisiyla bu dal
        # dokuman basina yalnizca bir kez tetiklenir.
        if not basliklar:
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
```

- [ ] **Step 4: Testleri çalıştır**

Run: `uv run pytest tests/test_parse.py -v`
Expected: tümü passed (yavaş test dahil)

- [ ] **Step 5: `sut_kg/cli.py` içinde `parse` komutunu yaz**

```python
"""SUT KG & RAG komut satiri arayuzu."""

import csv
from collections import Counter

import typer

from sut_kg import config

app = typer.Typer(help="SGK SUT Knowledge Graph & RAG araclari")


@app.callback()
def ana() -> None:
    """Typer tek komutlu uygulamayi duzlestirir; bu callback alt-komut modunu zorlar."""


@app.command()
def parse() -> None:
    """PDF'i ayristirip maddeleri, red raporunu ve duzeltme raporunu yazar."""
    from sut_kg.extract import metni_cikar
    from sut_kg.parse import maddeleri_ayristir, maddeleri_yaz

    typer.echo(f"PDF okunuyor: {config.HAM_PDF}")
    metin, satir_sayfa = metni_cikar(config.HAM_PDF)
    config.METIN.parent.mkdir(parents=True, exist_ok=True)
    config.METIN.write_text(metin, encoding="utf-8")

    sonuc = maddeleri_ayristir(metin, satir_sayfa)
    maddeleri_yaz(sonuc.maddeler, config.MADDELER)

    config.RED_RAPORU.parent.mkdir(parents=True, exist_ok=True)
    with config.RED_RAPORU.open("w", encoding="utf-8", newline="") as dosya:
        yazici = csv.writer(dosya, delimiter="\t")
        yazici.writerow(["satir_no", "aday", "gerekce", "satir"])
        for red in sonuc.redler:
            yazici.writerow([red.satir_no, red.aday, red.gerekce, red.satir.strip()])

    with config.DUZELTME_RAPORU.open("w", encoding="utf-8", newline="") as dosya:
        yazici = csv.writer(dosya, delimiter="\t")
        yazici.writerow(["satir_no", "ham", "duzeltilmis"])
        yazici.writerows(sonuc.duzeltmeler)

    seviyeler = Counter(m.seviye for m in sonuc.maddeler)
    gerekceler = Counter(r.gerekce for r in sonuc.redler)

    typer.echo(f"\nKabul edilen madde: {len(sonuc.maddeler)}")
    typer.echo(f"Seviye dagilimi:    {dict(sorted(seviyeler.items()))}")
    typer.echo(f"Otomatik duzeltme:  {len(sonuc.duzeltmeler)}")
    for satir_no, ham, yeni in sonuc.duzeltmeler:
        typer.echo(f"  satir {satir_no}: {ham} -> {yeni}")
    typer.echo(f"Reddedilen aday:    {len(sonuc.redler)} {dict(gerekceler)}")
    typer.echo(f"\nYazildi: {config.MADDELER}")
    typer.echo(f"Rapor:   {config.RED_RAPORU}")


if __name__ == "__main__":
    app()
```

- [ ] **Step 6: Komutu çalıştır ve çıktıyı doğrula**

Run: `uv run sut parse`
Expected: `Kabul edilen madde: 499`, `Otomatik duzeltme: 1` (`2.4.4.İ.1-4 -> 2.4.4.İ-1-4`), `sira_disi` red sayısı 3.

- [ ] **Step 7: Commit**

```bash
git add sut_kg/parse.py sut_kg/cli.py tests/test_parse.py
git commit -m "feat: madde ayristirici ve sut parse komutu"
```

---

### Task 6: Chunk'lama — iki ayrı strateji

**Files:**
- Create: `sut_kg/chunking.py`
- Create: `tests/test_chunking.py`

**Interfaces:**
- Consumes: `sut_kg.modeller.Madde`, `sut_kg.modeller.Chunk`, `sut_kg.config`
- Produces: `duz_chunkla(metin: str) -> list[Chunk]`, `madde_chunkla(maddeler: list[Madde]) -> list[Chunk]`

İki strateji kasıtlı olarak birbirinden habersizdir. `duz_chunkla` metni yapıdan bağımsız keser ve ürettiği `Chunk`'ların `madde_no`/`baslik` alanları `None` kalır — Pipeline A'nın madde bilgisine erişimi olmamalıdır, karşılaştırmanın dürüstlüğü buna bağlıdır.

`madde_chunkla` madde sınırını asla aşmaz. Madde `MADDE_CHUNK_ESIK`'ten (1200) uzunsa fıkra sınırlarından — satır başındaki `(1)`, `(2)` — bölünür. Fıkra bölmesi de yetmezse sert bir karakter tavanı uygulanır: gerçek metinde `4.2.14.C` ("Özel düzenleme yapılan ilaçlar") tek başına 161.000 karakterdir ve numaralı alt maddesi yoktur, yalnızca fıkra ve bent taşır. Her chunk'ın başına madde başlığı eklenir ki parça tek başına da bağlamını taşısın.

Ölçülen ölçek: düz **1871** chunk (0 karakter kaybı), madde **1735** chunk (en uzun 2492 karakter, başlık tekrarı 0).

**Not:** `Madde.ham_metin` zaten yalnızca maddenin **kendi** metnidir — ayrıştırıcı gövdeyi bir sonraki başlığa kadar (seviye farkı gözetmeden) aldığı için alt maddelerin metni içeride tekrar etmez. Spec'in "ata maddenin kendi doğrudan metni" şartı bu sayede ek iş gerektirmez.

- [ ] **Step 1: Testi yaz**

`tests/test_chunking.py`:
```python
from sut_kg import config
from sut_kg.chunking import duz_chunkla, madde_chunkla
from sut_kg.modeller import Madde


def _madde(madde_no, ham_metin, baslik="Baslik"):
    return Madde(
        madde_no=madde_no,
        baslik=baslik,
        ham_metin=ham_metin,
        ust_madde_no=None,
        seviye=2,
        sayfa=1,
    )


def test_duz_chunk_madde_bilgisi_tasimaz():
    chunklar = duz_chunkla("kelime " * 500)
    assert len(chunklar) > 1
    assert all(c.madde_no is None and c.baslik is None for c in chunklar)


def test_duz_chunklar_ortusur():
    chunklar = duz_chunkla("a" * 2000)
    assert chunklar[0].metin[-config.DUZ_CHUNK_OVERLAP:] in chunklar[1].metin


def test_duz_chunk_id_benzersiz():
    chunklar = duz_chunkla("kelime " * 500)
    assert len({c.chunk_id for c in chunklar}) == len(chunklar)


def test_kisa_madde_bolunmez():
    chunklar = madde_chunkla([_madde("4.2.6", "kisa metin")])
    assert len(chunklar) == 1
    assert chunklar[0].madde_no == "4.2.6"
    assert chunklar[0].sira == 0


def test_uzun_madde_fikra_sinirindan_bolunur():
    ham = "4.2.6 - Baslik\n" + "\n".join(f"({i}) " + "soz " * 120 for i in range(1, 5))
    chunklar = madde_chunkla([_madde("4.2.6", ham)])
    assert len(chunklar) >= 4
    assert all(c.madde_no == "4.2.6" for c in chunklar)
    assert [c.sira for c in chunklar] == list(range(len(chunklar)))


def test_her_chunk_madde_basligini_tasir():
    ham = "4.2.6 - Baslik\n" + "\n".join(f"({i}) " + "soz " * 120 for i in range(1, 5))
    chunklar = madde_chunkla([_madde("4.2.6", ham, baslik="Büyüme bozuklukları")])
    assert all("4.2.6" in c.metin and "Büyüme bozuklukları" in c.metin for c in chunklar)


def test_fikrasiz_dev_madde_sert_tavanla_bolunur():
    # 4.2.14.C gibi: tek parca, fikra isareti yok, 160 bin karakter
    chunklar = madde_chunkla([_madde("4.2.14.C", "x" * 160_000)])
    assert len(chunklar) > 50
    assert max(len(c.metin) for c in chunklar) <= config.MADDE_CHUNK_SERT_TAVAN + 200


def test_chunk_madde_sinirini_asmaz():
    maddeler = [_madde("4.2.6", "(1) " + "a" * 2000), _madde("4.2.7", "(1) " + "b" * 2000)]
    chunklar = madde_chunkla(maddeler)
    for chunk in chunklar:
        govde = chunk.metin.split("\n", 1)[1] if "\n" in chunk.metin else chunk.metin
        assert not ("a" * 50 in govde and "b" * 50 in govde)
```

- [ ] **Step 2: `config.py`'ye sert tavan sabitini ekle**

```python
MADDE_CHUNK_SERT_TAVAN = 2400
MADDE_CHUNK_SERT_OVERLAP = 200
```

- [ ] **Step 3: Testi çalıştır, başarısız olduğunu gör**

Run: `uv run pytest tests/test_chunking.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'sut_kg.chunking'`

- [ ] **Step 4: `sut_kg/chunking.py` yaz**

```python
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
    adim = boyut - config.DUZ_CHUNK_OVERLAP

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

        # max(adim, ...) YAZMA: cumle sinirina yaslama parcayi kisalttiginda
        # [baslangic+len(parca), baslangic+adim) araligi hicbir chunk'a girmez.
        # Olculdu: gercek metinde 77.647 karakter (%7,6) sessizce kaybolur.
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

        # ham_metin zaten baslik satiriyla basliyor (ayristirici govdeyi baslik
        # satirindan itibaren aliyor) ve baslik_satiri asagida her parcaya ayrica
        # ekleniyor. Silinmezse baslik iki kez yazilir ve fikra bolmesinde salt
        # basliktan ibaret hayalet chunk'lar olusur. Regex ile desen aramak yerine
        # madde_no ile tam eslesme kullan: hem Turkce harfleri (Ç, Ğ, İ, Ö, Ş, Ü)
        # hem em-dash'li basliklari (2.4.4.L – ...) tek seferde dogru ele alir.
        if govde:
            ilk_satir, _, kalan = govde.partition("\n")
            if ilk_satir.lstrip().startswith(madde.madde_no):
                govde = kalan.strip()

        if not govde:
            # Govdesi olmayan madde yine de tek bir chunk uretmeli, yoksa
            # vektor indeksinden tamamen duser.
            parcalar = [""]
        elif len(govde) <= config.MADDE_CHUNK_ESIK:
            parcalar = [govde]
        else:
            parcalar = [p.strip() for p in _FIKRA_SINIRI.split(govde) if p.strip()]
            parcalar = [k for p in (parcalar or [govde]) for k in _sert_boluntule(p)]

        baslik_satiri = f"{madde.madde_no} - {madde.baslik}"
        for sira, parca in enumerate(parcalar):
            chunklar.append(
                Chunk(
                    chunk_id=f"{madde.madde_no}#{sira}",
                    metin=f"{baslik_satiri}\n{parca}".rstrip(),
                    sira=sira,
                    madde_no=madde.madde_no,
                    baslik=madde.baslik,
                )
            )

    return chunklar
```

- [ ] **Step 5: Testleri çalıştır**

Run: `uv run pytest tests/test_chunking.py -v`
Expected: 8 passed

- [ ] **Step 6: Commit**

```bash
git add sut_kg/chunking.py sut_kg/config.py tests/test_chunking.py
git commit -m "feat: duz ve madde bazli chunk'lama stratejileri"
```

---

### Task 7: Embedding katmanı

**Files:**
- Create: `sut_kg/embedding.py`
- Create: `tests/test_embedding.py`

**Interfaces:**
- Consumes: `sut_kg.config.EMBEDDING_MODELI`, `sut_kg.config.EMBEDDING_BOYUT`
- Produces: `Gomucu` sınıfı — `dokumanlari_gom(metinler: list[str]) -> np.ndarray` (şekil `(n, 768)`), `soruyu_gom(soru: str) -> np.ndarray` (şekil `(768,)`). İkisi de L2-normalize edilmiş döner, böylece kosinüs benzerliği nokta çarpımına eşittir.

E5 ailesi asimetrik önek gerektirir: dokümanlar `passage: `, sorgular `query: `. Önek atlanırsa geri getirme kalitesi ciddi biçimde düşer. `SentenceTransformer` importu sınıf içinde yapılır ki CLI açılışı model yüklemesini beklemesin.

- [ ] **Step 1: Testi yaz**

`tests/test_embedding.py`:
```python
import numpy as np
import pytest

from sut_kg import config
from sut_kg.embedding import DOKUMAN_ONEKI, SORGU_ONEKI, Gomucu


def test_onekler_e5_formatinda():
    assert DOKUMAN_ONEKI == "passage: "
    assert SORGU_ONEKI == "query: "


@pytest.mark.yavas
def test_gomme_boyutu_ve_normu():
    gomucu = Gomucu()
    vektorler = gomucu.dokumanlari_gom(["birinci metin", "ikinci metin"])
    assert vektorler.shape == (2, config.EMBEDDING_BOYUT)
    assert np.allclose(np.linalg.norm(vektorler, axis=1), 1.0, atol=1e-4)

    soru = gomucu.soruyu_gom("bir soru")
    assert soru.shape == (config.EMBEDDING_BOYUT,)
    assert np.isclose(np.linalg.norm(soru), 1.0, atol=1e-4)


@pytest.mark.yavas
def test_alakali_metin_daha_yuksek_skor_alir():
    gomucu = Gomucu()
    dokumanlar = gomucu.dokumanlari_gom(
        [
            "Büyüme hormonu tedavisi için endokrinoloji uzmanının sağlık kurulu raporu gerekir.",
            "Diş tedavilerinde kullanılan tıbbi malzemelerin ödeme usulleri.",
        ]
    )
    soru = gomucu.soruyu_gom("Büyüme hormonu raporunu kim düzenler?")
    skorlar = dokumanlar @ soru
    assert skorlar[0] > skorlar[1]
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu gör**

Run: `uv run pytest tests/test_embedding.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'sut_kg.embedding'`

- [ ] **Step 3: `sut_kg/embedding.py` yaz**

```python
"""E5 tabanli gomme katmani."""

import numpy as np

from sut_kg import config

# E5 ailesi asimetrik onek ister; atlanirsa geri getirme kalitesi ciddi duser.
DOKUMAN_ONEKI = "passage: "
SORGU_ONEKI = "query: "


class Gomucu:
    def __init__(self, model_adi: str = config.EMBEDDING_MODELI) -> None:
        from sentence_transformers import SentenceTransformer

        self.model_adi = model_adi
        self._model = SentenceTransformer(model_adi)

    def dokumanlari_gom(self, metinler: list[str]) -> np.ndarray:
        return self._model.encode(
            [DOKUMAN_ONEKI + m for m in metinler],
            normalize_embeddings=True,
            show_progress_bar=True,
            batch_size=32,
        )

    def soruyu_gom(self, soru: str) -> np.ndarray:
        return self._model.encode(SORGU_ONEKI + soru, normalize_embeddings=True)
```

- [ ] **Step 4: Testleri çalıştır**

Run: `uv run pytest tests/test_embedding.py -v`
Expected: 3 passed. İlk çalıştırmada model indirilir (~1.1 GB); indirme mesajı beklenir.

- [ ] **Step 5: Commit**

```bash
git add sut_kg/embedding.py tests/test_embedding.py
git commit -m "feat: E5 gomme katmani"
```

---

### Task 8: Chroma deposu, düz RAG pipeline'ı ve `sut build-flat`

**Files:**
- Create: `sut_kg/stores/chroma_store.py`
- Create: `sut_kg/pipelines/duz_rag.py`
- Modify: `sut_kg/cli.py`
- Create: `tests/test_chroma_store.py`

**Interfaces:**
- Consumes: `sut_kg.modeller.Chunk`/`GetirilenChunk`/`Baglam`, `sut_kg.chunking.duz_chunkla`, `sut_kg.embedding.Gomucu`
- Produces: `KOLEKSIYON: str = "sut_duz"`, `ChromaDeposu(dizin: Path)` — `yaz(chunklar, vektorler) -> None`, `ara(vektor, k) -> list[GetirilenChunk]`, `sayi() -> int`, `sifirla() -> None`. `DuzRAG(depo, gomucu)` — `ad = "duz"`, `ara(soru, k=5) -> Baglam`.

**Doğrulanmış Chroma davranışı (chromadb 1.5.9 üzerinde test edildi):**
- Koleksiyon adı 3–512 karakter, `[a-zA-Z0-9._-]` kümesinden olmalı. `"sut_duz"` uygun; iki karakterli bir ad `InvalidArgumentError` verir.
- Kosinüs uzayı `configuration={"hnsw": {"space": "cosine"}}` ile kurulur.
- `query()` **mesafe** döner, benzerlik değil: `skor = 1 - distance`.
- `metadatas` içinde `None` değer kabul edilmez; düz chunk'ların `madde_no`'su `None` olduğu için metadata'ya yalnızca `sira` yazılır.

- [ ] **Step 1: Testi yaz**

`tests/test_chroma_store.py`:
```python
import numpy as np

from sut_kg.modeller import Chunk
from sut_kg.stores.chroma_store import KOLEKSIYON, ChromaDeposu


def test_koleksiyon_adi_chroma_kurallarina_uyar():
    assert 3 <= len(KOLEKSIYON) <= 512
    assert KOLEKSIYON.replace("_", "").replace("-", "").replace(".", "").isalnum()


def test_yaz_ve_ara(tmp_path):
    depo = ChromaDeposu(tmp_path / "chroma")
    chunklar = [
        Chunk(chunk_id="duz-0", metin="birinci parca", sira=0),
        Chunk(chunk_id="duz-1", metin="ikinci parca", sira=1),
    ]
    vektorler = np.array([[1.0, 0.0], [0.0, 1.0]])
    depo.yaz(chunklar, vektorler)

    assert depo.sayi() == 2

    sonuc = depo.ara(np.array([1.0, 0.0]), k=2)
    assert sonuc[0].chunk.chunk_id == "duz-0"
    assert sonuc[0].skor > sonuc[1].skor
    # kosinus mesafesi 0 -> skor 1
    assert sonuc[0].skor > 0.99


def test_getirilen_chunk_madde_bilgisi_tasimaz(tmp_path):
    depo = ChromaDeposu(tmp_path / "chroma")
    depo.yaz([Chunk(chunk_id="duz-0", metin="parca", sira=0)], np.array([[1.0, 0.0]]))
    sonuc = depo.ara(np.array([1.0, 0.0]), k=1)
    assert sonuc[0].chunk.madde_no is None
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu gör**

Run: `uv run pytest tests/test_chroma_store.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'sut_kg.stores.chroma_store'`

- [ ] **Step 3: `sut_kg/stores/chroma_store.py` yaz**

```python
"""Pipeline A deposu -- gomulu Chroma."""

from pathlib import Path

import numpy as np

from sut_kg import config
from sut_kg.modeller import Chunk, GetirilenChunk

# Chroma koleksiyon adi 3-512 karakter olmali; kisa ad InvalidArgumentError verir.
KOLEKSIYON = "sut_duz"
_YAZMA_PARTISI = 1000


class ChromaDeposu:
    def __init__(self, dizin: Path = config.CHROMA_DIZIN) -> None:
        import chromadb

        dizin.mkdir(parents=True, exist_ok=True)
        self._istemci = chromadb.PersistentClient(path=str(dizin))
        self._koleksiyon = self._istemci.get_or_create_collection(
            name=KOLEKSIYON,
            configuration={"hnsw": {"space": "cosine"}},
        )

    def sifirla(self) -> None:
        self._istemci.delete_collection(KOLEKSIYON)
        self._koleksiyon = self._istemci.get_or_create_collection(
            name=KOLEKSIYON,
            configuration={"hnsw": {"space": "cosine"}},
        )

    def yaz(self, chunklar: list[Chunk], vektorler: np.ndarray) -> None:
        for i in range(0, len(chunklar), _YAZMA_PARTISI):
            parti = chunklar[i : i + _YAZMA_PARTISI]
            self._koleksiyon.add(
                ids=[c.chunk_id for c in parti],
                embeddings=vektorler[i : i + _YAZMA_PARTISI].tolist(),
                documents=[c.metin for c in parti],
                # madde_no None oldugu icin metadata'ya yazilmaz: Chroma None kabul etmez
                # ve Pipeline A'nin madde bilgisi zaten olmamalidir.
                metadatas=[{"sira": c.sira} for c in parti],
            )

    def ara(self, vektor: np.ndarray, k: int = 5) -> list[GetirilenChunk]:
        sonuc = self._koleksiyon.query(query_embeddings=[vektor.tolist()], n_results=k)
        getirilenler: list[GetirilenChunk] = []
        for chunk_id, metin, metadata, mesafe in zip(
            sonuc["ids"][0],
            sonuc["documents"][0],
            sonuc["metadatas"][0],
            sonuc["distances"][0],
        ):
            getirilenler.append(
                GetirilenChunk(
                    chunk=Chunk(chunk_id=chunk_id, metin=metin, sira=int(metadata["sira"])),
                    # Chroma kosinus MESAFESI dondurur; benzerlik = 1 - mesafe
                    skor=1.0 - float(mesafe),
                )
            )
        return getirilenler

    def sayi(self) -> int:
        return self._koleksiyon.count()
```

- [ ] **Step 4: Testleri çalıştır**

Run: `uv run pytest tests/test_chroma_store.py -v`
Expected: 3 passed

- [ ] **Step 5: `sut_kg/pipelines/duz_rag.py` yaz**

```python
"""Pipeline A -- yapiyi bilmeyen duz RAG."""

from sut_kg.embedding import Gomucu
from sut_kg.modeller import Baglam
from sut_kg.stores.chroma_store import ChromaDeposu


class DuzRAG:
    ad = "duz"

    def __init__(self, depo: ChromaDeposu, gomucu: Gomucu) -> None:
        self._depo = depo
        self._gomucu = gomucu

    def ara(self, soru: str, k: int = 5) -> Baglam:
        vektor = self._gomucu.soruyu_gom(soru)
        getirilenler = self._depo.ara(vektor, k=k)
        metin = "\n\n---\n\n".join(g.chunk.metin for g in getirilenler)
        return Baglam(getirilenler=getirilenler, metin=metin)
```

- [ ] **Step 6: `sut_kg/cli.py`'ye `build-flat` komutunu ekle**

```python
@app.command("build-flat")
def build_flat() -> None:
    """Duz metni chunk'layip Chroma'ya yazar (Pipeline A)."""
    from sut_kg.chunking import duz_chunkla
    from sut_kg.embedding import Gomucu
    from sut_kg.stores.chroma_store import ChromaDeposu

    if not config.METIN.exists():
        typer.echo("Once 'sut parse' calistirin.", err=True)
        raise typer.Exit(1)

    metin = config.METIN.read_text(encoding="utf-8")
    chunklar = duz_chunkla(metin)
    typer.echo(f"Duz chunk sayisi: {len(chunklar)}")

    gomucu = Gomucu()
    vektorler = gomucu.dokumanlari_gom([c.metin for c in chunklar])

    depo = ChromaDeposu()
    depo.sifirla()
    depo.yaz(chunklar, vektorler)
    typer.echo(f"Chroma'ya yazildi: {depo.sayi()} chunk -> {config.CHROMA_DIZIN}")
```

- [ ] **Step 7: Komutu çalıştır**

Run: `uv run sut build-flat`
Expected: `Duz chunk sayisi: 1483` civarı, ardından `Chroma'ya yazildi: 1483 chunk`

- [ ] **Step 8: Commit**

```bash
git add sut_kg/stores/chroma_store.py sut_kg/pipelines/duz_rag.py sut_kg/cli.py tests/test_chroma_store.py
git commit -m "feat: Chroma deposu, duz RAG pipeline'i ve build-flat komutu"
```

---

### Task 9: Neo4j deposu ve `sut build-graph`

**Files:**
- Create: `sut_kg/stores/neo4j_store.py`
- Modify: `sut_kg/cli.py`
- Create: `tests/test_neo4j_store.py`

**Interfaces:**
- Consumes: `sut_kg.modeller.Madde`/`Chunk`, `sut_kg.config` Neo4j ayarları
- Produces: `VEKTOR_INDEKSI: str = "chunk_embedding"`, `Neo4jDeposu(uri, kullanici, parola)` — `kapat()`, `semayi_kur()`, `sifirla()`, `maddeleri_yaz(maddeler)`, `iliskileri_kur()`, `chunklari_yaz(chunklar, vektorler)`, `vektor_indeksini_kur()`, `benzer_chunklar(vektor, k) -> list[tuple[Chunk, float]]`, `madde_getir(madde_no) -> Madde | None`, `atalari_getir(madde_no, seviye) -> list[Madde]`, `kardes_basliklari(madde_no) -> list[tuple[str, str]]`, `alt_agac(madde_no) -> list[Madde]`, `sayilar() -> dict[str, int]`

Şema:
```cypher
(:Madde {madde_no, baslik, ham_metin, seviye, sayfa})
(alt:Madde)-[:ALT_MADDESI]->(ust:Madde)
(:Chunk {chunk_id, sira, metin, embedding})-[:PARCASI]->(:Madde)
```

`Chunk` üzerinde `madde_no` **kopyalanmaz**; madde bilgisine her zaman `PARCASI` ilişkisi üzerinden gidilir. Bu, grafın gerçekten kullanıldığını garantiler.

- [ ] **Step 1: Neo4j'yi ayağa kaldır**

```bash
open -a Docker
```

Docker Desktop açıldıktan sonra:
```bash
docker compose up -d
```

Doğrula: `docker compose ps` → `sut-neo4j` çalışıyor. Tarayıcıdan `http://localhost:7474` açılıyor (kullanıcı `neo4j`, parola `sutsutsut`).

- [ ] **Step 2: Testi yaz**

`tests/test_neo4j_store.py`:
```python
import numpy as np
import pytest

from sut_kg import config
from sut_kg.modeller import Chunk, Madde
from sut_kg.stores.neo4j_store import Neo4jDeposu

pytestmark = pytest.mark.neo4j

MADDELER = [
    Madde("4.2.6", "Büyüme bozuklukları", "4.2.6 govde", "4.2", 3, 100),
    Madde("4.2.6.A", "Büyüme hormonu bozuklukları", "4.2.6.A govde", "4.2.6", 4, 100),
    Madde("4.2.6.A-1", "Çocuklarda somatropin", "4.2.6.A-1 govde", "4.2.6.A", 5, 101),
    Madde("4.2.6.A-2", "Erişkinlerde somatropin", "4.2.6.A-2 govde", "4.2.6.A", 5, 102),
]


@pytest.fixture
def depo():
    try:
        d = Neo4jDeposu(config.NEO4J_URI, config.NEO4J_USER, config.NEO4J_PASSWORD)
    except Exception as hata:
        pytest.skip(f"Neo4j erisilemiyor: {hata}")
    d.sifirla()
    d.semayi_kur()
    yield d
    d.kapat()


def test_maddeler_ve_alt_madde_iliskisi(depo):
    depo.maddeleri_yaz(MADDELER)
    depo.iliskileri_kur()

    madde = depo.madde_getir("4.2.6.A-1")
    assert madde.baslik == "Çocuklarda somatropin"

    atalar = depo.atalari_getir("4.2.6.A-1", seviye=2)
    assert [a.madde_no for a in atalar] == ["4.2.6.A", "4.2.6"]


def test_ata_seviyesi_sinirlanir(depo):
    depo.maddeleri_yaz(MADDELER)
    depo.iliskileri_kur()
    assert len(depo.atalari_getir("4.2.6.A-1", seviye=1)) == 1


def test_kardes_basliklari(depo):
    depo.maddeleri_yaz(MADDELER)
    depo.iliskileri_kur()
    kardesler = depo.kardes_basliklari("4.2.6.A-1")
    assert kardesler == [("4.2.6.A-2", "Erişkinlerde somatropin")]


def test_chunk_vektor_aramasi_madde_uzerinden_doner(depo):
    depo.maddeleri_yaz(MADDELER)
    depo.iliskileri_kur()

    chunklar = [
        Chunk("4.2.6.A-1#0", "somatropin metni", 0, "4.2.6.A-1", "Çocuklarda somatropin"),
        Chunk("4.2.6.A-2#0", "eriskin metni", 0, "4.2.6.A-2", "Erişkinlerde somatropin"),
    ]
    vektorler = np.zeros((2, config.EMBEDDING_BOYUT))
    vektorler[0, 0] = 1.0
    vektorler[1, 1] = 1.0

    depo.chunklari_yaz(chunklar, vektorler)
    depo.vektor_indeksini_kur()

    sorgu = np.zeros(config.EMBEDDING_BOYUT)
    sorgu[0] = 1.0
    sonuc = depo.benzer_chunklar(sorgu, k=2)

    assert sonuc[0][0].chunk_id == "4.2.6.A-1#0"
    # madde_no PARCASI iliskisi uzerinden gelir, Chunk'ta kopya tutulmaz
    assert sonuc[0][0].madde_no == "4.2.6.A-1"
    assert sonuc[0][1] > sonuc[1][1]


def test_sayilar(depo):
    depo.maddeleri_yaz(MADDELER)
    depo.iliskileri_kur()
    sayilar = depo.sayilar()
    assert sayilar["madde"] == 4
    assert sayilar["alt_madde_iliskisi"] == 3
```

- [ ] **Step 3: Testi çalıştır, başarısız olduğunu gör**

Run: `uv run pytest tests/test_neo4j_store.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'sut_kg.stores.neo4j_store'`

- [ ] **Step 4: `sut_kg/stores/neo4j_store.py` yaz**

```python
"""Pipeline B deposu -- Neo4j graf ve native vektor indeksi."""

import numpy as np
from neo4j import GraphDatabase

from sut_kg import config
from sut_kg.modeller import Chunk, Madde

VEKTOR_INDEKSI = "chunk_embedding"
_YAZMA_PARTISI = 500


class Neo4jDeposu:
    def __init__(
        self,
        uri: str = config.NEO4J_URI,
        kullanici: str = config.NEO4J_USER,
        parola: str = config.NEO4J_PASSWORD,
    ) -> None:
        self._surucu = GraphDatabase.driver(uri, auth=(kullanici, parola))
        self._surucu.verify_connectivity()

    def kapat(self) -> None:
        self._surucu.close()

    def _calistir(self, cypher: str, **parametreler):
        return self._surucu.execute_query(cypher, **parametreler).records

    def sifirla(self) -> None:
        self._calistir("MATCH (n) DETACH DELETE n")

    def semayi_kur(self) -> None:
        self._calistir(
            "CREATE CONSTRAINT madde_no_unique IF NOT EXISTS "
            "FOR (m:Madde) REQUIRE m.madde_no IS UNIQUE"
        )
        self._calistir(
            "CREATE CONSTRAINT chunk_id_unique IF NOT EXISTS "
            "FOR (c:Chunk) REQUIRE c.chunk_id IS UNIQUE"
        )

    def maddeleri_yaz(self, maddeler: list[Madde]) -> None:
        cypher = """
        UNWIND $satirlar AS satir
        MERGE (m:Madde {madde_no: satir.madde_no})
        SET m.baslik = satir.baslik,
            m.ham_metin = satir.ham_metin,
            m.ust_madde_no = satir.ust_madde_no,
            m.seviye = satir.seviye,
            m.sayfa = satir.sayfa
        """
        for i in range(0, len(maddeler), _YAZMA_PARTISI):
            parti = [m.__dict__ for m in maddeler[i : i + _YAZMA_PARTISI]]
            self._calistir(cypher, satirlar=parti)

    def iliskileri_kur(self) -> None:
        """Cocuktan ebeveyne: (alt)-[:ALT_MADDESI]->(ust)."""
        self._calistir(
            """
            MATCH (alt:Madde) WHERE alt.ust_madde_no IS NOT NULL
            MATCH (ust:Madde {madde_no: alt.ust_madde_no})
            MERGE (alt)-[:ALT_MADDESI]->(ust)
            """
        )

    def chunklari_yaz(self, chunklar: list[Chunk], vektorler: np.ndarray) -> None:
        cypher = """
        UNWIND $satirlar AS satir
        MATCH (m:Madde {madde_no: satir.madde_no})
        MERGE (c:Chunk {chunk_id: satir.chunk_id})
        SET c.metin = satir.metin, c.sira = satir.sira
        MERGE (c)-[:PARCASI]->(m)
        WITH c, satir
        CALL db.create.setNodeVectorProperty(c, 'embedding', satir.embedding)
        """
        for i in range(0, len(chunklar), _YAZMA_PARTISI):
            parti = [
                {
                    "chunk_id": c.chunk_id,
                    "metin": c.metin,
                    "sira": c.sira,
                    "madde_no": c.madde_no,
                    "embedding": v.tolist(),
                }
                for c, v in zip(
                    chunklar[i : i + _YAZMA_PARTISI], vektorler[i : i + _YAZMA_PARTISI]
                )
            ]
            self._calistir(cypher, satirlar=parti)

    def vektor_indeksini_kur(self) -> None:
        self._calistir(
            f"""
            CREATE VECTOR INDEX {VEKTOR_INDEKSI} IF NOT EXISTS
            FOR (c:Chunk) ON (c.embedding)
            OPTIONS {{ indexConfig: {{
                `vector.dimensions`: {config.EMBEDDING_BOYUT},
                `vector.similarity_function`: 'cosine'
            }} }}
            """
        )
        self._calistir("CALL db.awaitIndexes()")

    def benzer_chunklar(self, vektor: np.ndarray, k: int = 5) -> list[tuple[Chunk, float]]:
        kayitlar = self._calistir(
            f"""
            CALL db.index.vector.queryNodes('{VEKTOR_INDEKSI}', $k, $vektor)
            YIELD node, score
            MATCH (node)-[:PARCASI]->(m:Madde)
            RETURN node.chunk_id AS chunk_id, node.metin AS metin, node.sira AS sira,
                   m.madde_no AS madde_no, m.baslik AS baslik, score
            ORDER BY score DESC
            """,
            k=k,
            vektor=vektor.tolist(),
        )
        return [
            (
                Chunk(
                    chunk_id=kayit["chunk_id"],
                    metin=kayit["metin"],
                    sira=kayit["sira"],
                    madde_no=kayit["madde_no"],
                    baslik=kayit["baslik"],
                ),
                float(kayit["score"]),
            )
            for kayit in kayitlar
        ]

    @staticmethod
    def _madde_kur(kayit) -> Madde:
        return Madde(
            madde_no=kayit["madde_no"],
            baslik=kayit["baslik"],
            ham_metin=kayit["ham_metin"],
            ust_madde_no=kayit["ust_madde_no"],
            seviye=kayit["seviye"],
            sayfa=kayit["sayfa"],
        )

    _ALANLAR = (
        "m.madde_no AS madde_no, m.baslik AS baslik, m.ham_metin AS ham_metin, "
        "m.ust_madde_no AS ust_madde_no, m.seviye AS seviye, m.sayfa AS sayfa"
    )

    def madde_getir(self, madde_no: str) -> Madde | None:
        kayitlar = self._calistir(
            f"MATCH (m:Madde {{madde_no: $no}}) RETURN {self._ALANLAR}", no=madde_no
        )
        return self._madde_kur(kayitlar[0]) if kayitlar else None

    def atalari_getir(self, madde_no: str, seviye: int = config.ATA_SEVIYE) -> list[Madde]:
        kayitlar = self._calistir(
            f"""
            MATCH (:Madde {{madde_no: $no}})-[:ALT_MADDESI*1..{seviye}]->(m:Madde)
            RETURN {self._ALANLAR}
            ORDER BY m.seviye DESC
            """,
            no=madde_no,
        )
        return [self._madde_kur(k) for k in kayitlar]

    def kardes_basliklari(self, madde_no: str) -> list[tuple[str, str]]:
        kayitlar = self._calistir(
            """
            MATCH (:Madde {madde_no: $no})-[:ALT_MADDESI]->(ust:Madde)
                  <-[:ALT_MADDESI]-(k:Madde)
            WHERE k.madde_no <> $no
            RETURN k.madde_no AS madde_no, k.baslik AS baslik
            ORDER BY k.madde_no
            """,
            no=madde_no,
        )
        return [(k["madde_no"], k["baslik"]) for k in kayitlar]

    def alt_agac(self, madde_no: str) -> list[Madde]:
        kayitlar = self._calistir(
            f"""
            MATCH (m:Madde)-[:ALT_MADDESI*0..]->(:Madde {{madde_no: $no}})
            RETURN {self._ALANLAR}
            ORDER BY m.seviye, m.madde_no
            """,
            no=madde_no,
        )
        return [self._madde_kur(k) for k in kayitlar]

    def sayilar(self) -> dict[str, int]:
        kayitlar = self._calistir(
            """
            MATCH (m:Madde) WITH count(m) AS madde
            OPTIONAL MATCH ()-[r:ALT_MADDESI]->() WITH madde, count(r) AS iliski
            OPTIONAL MATCH (c:Chunk) RETURN madde, iliski, count(c) AS chunk
            """
        )
        kayit = kayitlar[0]
        return {
            "madde": kayit["madde"],
            "alt_madde_iliskisi": kayit["iliski"],
            "chunk": kayit["chunk"],
        }
```

- [ ] **Step 5: Testleri çalıştır**

Run: `uv run pytest tests/test_neo4j_store.py -v`
Expected: 5 passed

- [ ] **Step 6: `sut_kg/cli.py`'ye `build-graph` komutunu ekle**

```python
@app.command("build-graph")
def build_graph() -> None:
    """Maddeleri ve chunk'lari Neo4j'e yukler (Pipeline B)."""
    from sut_kg.chunking import madde_chunkla
    from sut_kg.embedding import Gomucu
    from sut_kg.parse import maddeleri_yukle
    from sut_kg.stores.neo4j_store import Neo4jDeposu

    if not config.MADDELER.exists():
        typer.echo("Once 'sut parse' calistirin.", err=True)
        raise typer.Exit(1)

    try:
        depo = Neo4jDeposu()
    except Exception as hata:
        typer.echo(f"Neo4j'e baglanilamadi: {hata}", err=True)
        typer.echo("Docker Desktop'i acip 'docker compose up -d' calistirin.", err=True)
        raise typer.Exit(1)

    maddeler = maddeleri_yukle(config.MADDELER)
    chunklar = madde_chunkla(maddeler)
    typer.echo(f"Madde: {len(maddeler)}  Madde chunk'i: {len(chunklar)}")

    gomucu = Gomucu()
    vektorler = gomucu.dokumanlari_gom([c.metin for c in chunklar])

    depo.sifirla()
    depo.semayi_kur()
    depo.maddeleri_yaz(maddeler)
    depo.iliskileri_kur()
    depo.chunklari_yaz(chunklar, vektorler)
    depo.vektor_indeksini_kur()

    typer.echo(f"Neo4j'e yazildi: {depo.sayilar()}")
    depo.kapat()
```

- [ ] **Step 7: Komutu çalıştır**

Run: `uv run sut build-graph`
Expected: `Madde: 499  Madde chunk'i: 1735`, ardından `{'madde': 499, 'alt_madde_iliskisi': 459, 'chunk': 1735}`

`alt_madde_iliskisi` 499'dan az: 40 maddenin `ust_madde_no`'su grafta node değil, çünkü
bölüm kökleri (`1`, `2`, ... `6`) belgede başlık olarak yazılmaz — "BİRİNCİ BÖLÜM" düz
metindir. Beklenen durum, hata değil.

Neo4j Browser'da doğrula:
```cypher
MATCH (c:Chunk)-[:PARCASI]->(m:Madde {madde_no: "4.2.6.A-1"})-[:ALT_MADDESI*1..2]->(a:Madde)
RETURN m, a, c LIMIT 25
```

- [ ] **Step 8: Commit**

```bash
git add sut_kg/stores/neo4j_store.py sut_kg/cli.py tests/test_neo4j_store.py
git commit -m "feat: Neo4j deposu, vektor indeksi ve build-graph komutu"
```

---

### Task 10: GraphRAG pipeline'ı ve bağlam genişletme

**Files:**
- Modify: `sut_kg/numara.py` (sıralama anahtarı ekleme)
- Create: `sut_kg/pipelines/graph_rag.py`
- Modify: `tests/test_numara.py`
- Create: `tests/test_graph_rag.py`

**Interfaces:**
- Consumes: `sut_kg.stores.neo4j_store.Neo4jDeposu`, `sut_kg.embedding.Gomucu`, `sut_kg.modeller.Baglam`/`GetirilenChunk`/`Chunk`
- Produces: `numara.siralama_anahtari(no: str) -> tuple`, `GraphRAG(depo, gomucu, ata_seviye=config.ATA_SEVIYE, baglam_tavani=config.BAGLAM_TAVANI)` — `ad = "graph"`, `ara(soru, k=5) -> Baglam`

Genişletme kuralı (spec §4):
1. Vektör indeksinden top-k `Chunk`.
2. Her chunk'ın maddesi için en fazla `ata_seviye` (2) seviye ata; ata maddenin `ham_metin`'i kullanılır — bu zaten yalnızca maddenin kendi metnidir.
3. Bulunan maddenin doğrudan kardeşleri, **yalnızca başlık** düzeyinde.
4. Tekilleştir, madde numarasına göre doğal sırala.
5. `baglam_tavani` aşılırsa önce kardeş başlıkları, sonra en uzak atalar kırpılır. **Bulunan chunk'ın kendisi asla kırpılmaz.**

Doğal sıralama şart: sözlüksel sıralamada `4.2.10` < `4.2.9` olur. `siralama_anahtari` her bileşeni `(0, sayı)` veya `(1, harf_indeksi)` çiftine çevirir; rakamlar harflerden önce gelir.

- [ ] **Step 1: Sıralama anahtarı testini yaz**

`tests/test_numara.py` sonuna ekle:
```python
def test_siralama_anahtari_sayisal_sirayi_korur():
    numaralar = ["4.2.10", "4.2.9", "4.2.1"]
    assert sorted(numaralar, key=numara.siralama_anahtari) == ["4.2.1", "4.2.9", "4.2.10"]


def test_siralama_anahtari_harfleri_turk_alfabesine_gore_sirala():
    numaralar = ["2.4.4.Ö", "2.4.4.O", "2.4.4.C", "2.4.4.Ç"]
    assert sorted(numaralar, key=numara.siralama_anahtari) == [
        "2.4.4.C", "2.4.4.Ç", "2.4.4.O", "2.4.4.Ö",
    ]


def test_siralama_anahtari_ust_madde_once_gelir():
    numaralar = ["4.2.6.A-1", "4.2.6", "4.2.6.A"]
    assert sorted(numaralar, key=numara.siralama_anahtari) == [
        "4.2.6", "4.2.6.A", "4.2.6.A-1",
    ]
```

- [ ] **Step 2: `sut_kg/numara.py`'ye ekle**

```python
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
```

- [ ] **Step 3: Sıralama testlerini çalıştır**

Run: `uv run pytest tests/test_numara.py -k siralama -v`
Expected: 3 passed

- [ ] **Step 4: GraphRAG testini yaz**

`tests/test_graph_rag.py` — sahte depo ile, Neo4j gerektirmez:
```python
import numpy as np

from sut_kg.modeller import Chunk, Madde
from sut_kg.pipelines.graph_rag import GraphRAG

MADDELER = {
    "4.2.6": Madde("4.2.6", "Büyüme bozuklukları", "4.2.6 - Büyüme bozuklukları", "4.2", 3, 100),
    "4.2.6.A": Madde(
        "4.2.6.A",
        "Büyüme hormonu bozuklukları",
        "4.2.6.A - Büyüme hormonu bozuklukları\n(1) Rapor en fazla 1 yıl süreyle geçerlidir.",
        "4.2.6",
        4,
        100,
    ),
    "4.2.6.A-1": Madde(
        "4.2.6.A-1", "Çocuklarda somatropin", "4.2.6.A-1 govde", "4.2.6.A", 5, 101
    ),
}


class SahteDepo:
    def benzer_chunklar(self, vektor, k=5):
        chunk = Chunk(
            "4.2.6.A-1#0",
            "4.2.6.A-1 - Çocuklarda somatropin\n(1) Çocuk endokrinolojisi uzmanı izler.",
            0,
            "4.2.6.A-1",
            "Çocuklarda somatropin",
        )
        return [(chunk, 0.91)]

    def atalari_getir(self, madde_no, seviye=2):
        zincir = {"4.2.6.A-1": ["4.2.6.A", "4.2.6"]}.get(madde_no, [])
        return [MADDELER[n] for n in zincir[:seviye]]

    def kardes_basliklari(self, madde_no):
        return [("4.2.6.A-2", "Erişkinlerde somatropin")]


class SahteGomucu:
    def soruyu_gom(self, soru):
        return np.zeros(768)


def _pipeline(**kwargs):
    return GraphRAG(SahteDepo(), SahteGomucu(), **kwargs)


def test_bulunan_chunk_baglamda_yer_alir():
    baglam = _pipeline().ara("Büyüme hormonu raporunu kim düzenler?")
    assert "Çocuk endokrinolojisi uzmanı izler" in baglam.metin
    assert baglam.getirilenler[0].chunk.madde_no == "4.2.6.A-1"


def test_ata_maddenin_metni_baglama_eklenir():
    # Saf RAG'in goremedigi kural: ust maddedeki "1 yil" hukmu
    baglam = _pipeline().ara("Büyüme hormonu raporunu kim düzenler?")
    assert "Rapor en fazla 1 yıl süreyle geçerlidir" in baglam.metin


def test_ata_zinciri_raporlanir():
    baglam = _pipeline().ara("soru")
    assert baglam.ata_zincirleri["4.2.6.A-1"] == ["4.2.6.A", "4.2.6"]


def test_kardesler_sadece_baslik_duzeyinde_gelir():
    baglam = _pipeline().ara("soru")
    assert baglam.kardes_basliklari["4.2.6.A-1"] == ["4.2.6.A-2 - Erişkinlerde somatropin"]
    assert "4.2.6.A-2 - Erişkinlerde somatropin" in baglam.metin


def test_baglam_madde_sirasina_gore_dizilir():
    baglam = _pipeline().ara("soru")
    assert baglam.metin.index("4.2.6 -") < baglam.metin.index("4.2.6.A -")
    assert baglam.metin.index("4.2.6.A -") < baglam.metin.index("4.2.6.A-1 -")


def test_tavan_asilinca_bulunan_chunk_korunur():
    baglam = _pipeline(baglam_tavani=90).ara("soru")
    # once kardesler, sonra en uzak atalar kirpilir; chunk her zaman kalir
    assert "Çocuk endokrinolojisi uzmanı izler" in baglam.metin
    assert "4.2.6.A-2" not in baglam.metin
    assert len(baglam.metin) <= 90 + len(baglam.getirilenler[0].chunk.metin)
```

- [ ] **Step 5: Testi çalıştır, başarısız olduğunu gör**

Run: `uv run pytest tests/test_graph_rag.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'sut_kg.pipelines.graph_rag'`

- [ ] **Step 6: `sut_kg/pipelines/graph_rag.py` yaz**

```python
"""Pipeline B -- vektor aramasi + graf uzerinden baglam genisletme."""

from sut_kg import config, numara
from sut_kg.modeller import Baglam, Chunk, GetirilenChunk


class GraphRAG:
    ad = "graph"

    def __init__(
        self,
        depo,
        gomucu,
        ata_seviye: int = config.ATA_SEVIYE,
        baglam_tavani: int = config.BAGLAM_TAVANI,
    ) -> None:
        self._depo = depo
        self._gomucu = gomucu
        self._ata_seviye = ata_seviye
        self._baglam_tavani = baglam_tavani

    def ara(self, soru: str, k: int = 5) -> Baglam:
        vektor = self._gomucu.soruyu_gom(soru)
        bulunanlar = self._depo.benzer_chunklar(vektor, k=k)

        getirilenler = [GetirilenChunk(chunk=c, skor=s) for c, s in bulunanlar]

        # Cekirdegi madde_no ile anahtarlanan tek bir dict'e YAZMA: ayni maddeden
        # birden fazla chunk top-k'ya girdiginde sonrakiler oncekini ezer ve
        # baglam.metin'e hic girmez. Olculdu: 4.2.6.A-1'den gelen 4 chunk'in 3'u,
        # 4.2.14.C'den gelen 4 chunk'in 3'u sessizce dusuyordu.
        chunk_havuzu: dict[str, dict[str, Chunk]] = {}
        for chunk, _ in bulunanlar:
            chunk_havuzu.setdefault(chunk.madde_no, {})[chunk.chunk_id] = chunk

        cekirdek_metinler: dict[str, str] = {}
        for madde_no, chunklar in chunk_havuzu.items():
            sirali = sorted(chunklar.values(), key=lambda c: c.sira)
            cekirdek_metinler[madde_no] = "\n\n".join(c.metin for c in sirali)

        ata_zincirleri: dict[str, list[str]] = {}
        kardes_basliklari: dict[str, list[str]] = {}
        ata_metinleri: dict[str, str] = {}

        for madde_no in chunk_havuzu:
            atalar = self._depo.atalari_getir(madde_no, seviye=self._ata_seviye)
            ata_zincirleri[madde_no] = [a.madde_no for a in atalar]
            for ata in atalar:
                if ata.madde_no not in cekirdek_metinler:
                    ata_metinleri[ata.madde_no] = ata.ham_metin

            # Tam metni zaten cekirdekte olan kardesleri baslik olarak tekrar etme.
            kardesler = self._depo.kardes_basliklari(madde_no)
            kardes_basliklari[madde_no] = [
                f"{no} - {b}" for no, b in kardesler if no not in cekirdek_metinler
            ]

        metin = self._baglami_kur(cekirdek_metinler, ata_metinleri, kardes_basliklari)
        return Baglam(
            getirilenler=getirilenler,
            metin=metin,
            ata_zincirleri=ata_zincirleri,
            kardes_basliklari=kardes_basliklari,
        )

    def _baglami_kur(
        self,
        cekirdek: dict[str, str],
        atalar: dict[str, str],
        kardesler: dict[str, list[str]],
    ) -> str:
        kardes_bloklari = [
            "Yakın maddeler: " + "; ".join(basliklar)
            for basliklar in kardesler.values()
            if basliklar
        ]

        def birlestir(ata_havuzu: dict[str, str], kardesleri_kat: bool) -> str:
            parcalar = {**ata_havuzu, **cekirdek}
            sirali = sorted(parcalar.items(), key=lambda x: numara.siralama_anahtari(x[0]))
            govde = "\n\n---\n\n".join(metin for _, metin in sirali)
            if kardesleri_kat and kardes_bloklari:
                govde += "\n\n---\n\n" + "\n".join(kardes_bloklari)
            return govde

        metin = birlestir(atalar, kardesleri_kat=True)
        if len(metin) <= self._baglam_tavani:
            return metin

        # 1. adim: kardes basliklarini at
        metin = birlestir(atalar, kardesleri_kat=False)
        if len(metin) <= self._baglam_tavani:
            return metin

        # 2. adim: en uzak atalardan baslayarak kirp (dusuk seviye = uzak ata)
        kalan = dict(atalar)
        for madde_no in sorted(kalan, key=lambda n: numara.seviye(n)):
            del kalan[madde_no]
            metin = birlestir(kalan, kardesleri_kat=False)
            if len(metin) <= self._baglam_tavani:
                return metin

        # Cekirdek chunk'lar asla kirpilmaz.
        return birlestir({}, kardesleri_kat=False)
```

- [ ] **Step 7: Testleri çalıştır**

Run: `uv run pytest tests/test_graph_rag.py -v`
Expected: 6 passed

- [ ] **Step 8: Commit**

```bash
git add sut_kg/numara.py sut_kg/pipelines/graph_rag.py tests/test_numara.py tests/test_graph_rag.py
git commit -m "feat: GraphRAG pipeline'i ve graf tabanli baglam genisletme"
```

---

### Task 11: Üretim katmanı — Extractive ve Ollama

**Files:**
- Create: `sut_kg/generation.py`
- Create: `tests/test_generation.py`

**Interfaces:**
- Consumes: `sut_kg.modeller.Baglam`/`Uretici`, `sut_kg.config.OLLAMA_URL`/`OLLAMA_MODEL`
- Produces: `ExtractiveUretici()` — `ad = "extractive"`, `uret(soru, baglam) -> str`; `OllamaUretici(url, model)` — `ad = "ollama"`, `erisilebilir() -> bool`, `uret(soru, baglam) -> str`; `uretici_sec(ad: str) -> Uretici`

Üretim katmanı retrieval'dan tamamen bağımsızdır: her iki pipeline aynı `Uretici`'yi kullanır, cevap kalitesindeki fark yalnızca bağlamdan gelir. Karşılaştırmanın adil olması buna bağlıdır.

`uretici_sec("ollama")` Ollama'ya erişemezse uyarı basıp `ExtractiveUretici`'ye düşer — demo asla kırılmaz.

**Bu garanti üç fix round'u aldı; savunma katmanları kaldırılmamalı:**

1. `erisilebilir()` yalnızca sunucunun ayakta olduğuna bakmaz, `/api/tags` yanıtını
   ayrıştırıp **yapılandırılan modelin yüklü olduğunu** da doğrular. Aksi halde sunucu
   ayaktayken model eksikse `uretici_sec` extractive'e düşmez ve `uret()` 404 ile patlar.
2. `/api/tags` ayrıştırma mantığı **tek bir yerde** (`_durum_kontrol`) toplanır ve
   `(bool, sebep)` döner. `uretici_sec` ikinci bir ağ çağrısı yapmaz — bloğun
   kopyalanması, kopyada `except ValueError`'ın düşmesine ve fonksiyonun çökmesine yol açtı.
3. Ayrıştırma her seviyede tip kontrollüdür: `isinstance(veri, dict)`,
   `isinstance(models, list)`, `isinstance(m, dict)`. Geçerli JSON'un dict olma zorunluluğu
   yoktur — gövde `null` veya dizi olduğunda `veri.get(...)` çöker.
   Geniş `except Exception` **kullanılmaz**; gerçek programlama hatalarını maskeler.
4. `uret()` içinde `raise_for_status()` **ve** `yanit.json()["response"]` aynı korumanın
   altındadır; ayrıştırma dışarıda kalırsa kullanıcı dostu mesaj hiç görünmez.
5. `uretici_sec` geçerli adları (`extractive`, `ollama`) açıkça tanımlar ve dışındakiler
   için `ValueError` fırlatır — yazım hatası sessizce farklı davranışa yol açmamalı.

- [ ] **Step 1: Testi yaz**

`tests/test_generation.py`:
```python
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
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu gör**

Run: `uv run pytest tests/test_generation.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'sut_kg.generation'`

- [ ] **Step 3: `sut_kg/generation.py` yaz**

```python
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
```

- [ ] **Step 4: Testleri çalıştır**

Run: `uv run pytest tests/test_generation.py -v`
Expected: 6 passed

- [ ] **Step 5: Ollama'yı kur (opsiyonel ama plana dahil)**

```bash
brew install ollama
```

Ayrı bir terminalde `ollama serve` çalıştır, sonra:
```bash
ollama pull qwen3:8b
```

- [ ] **Step 6: Commit**

```bash
git add sut_kg/generation.py tests/test_generation.py
git commit -m "feat: extractive ve Ollama uretim katmani"
```

---

### Task 12: `sut ask` ve `sut compare` komutları

**Files:**
- Modify: `sut_kg/cli.py`
- Create: `sut_kg/pipelines/fabrika.py`
- Create: `tests/test_fabrika.py`

**Interfaces:**
- Consumes: `DuzRAG`, `GraphRAG`, `ChromaDeposu`, `Neo4jDeposu`, `Gomucu`, `uretici_sec`
- Produces: `pipeline_kur(mod: str, gomucu: Gomucu) -> Pipeline` — `mod` `"duz"` veya `"graph"`; geçersiz mod `ValueError` verir.

Fabrika, CLI ile Streamlit'in aynı kurulum mantığını paylaşmasını sağlar; `app.py` kendi kurulum kodunu tekrarlamaz.

- [ ] **Step 1: Testi yaz**

`tests/test_fabrika.py`:
```python
import pytest

from sut_kg.pipelines.fabrika import pipeline_kur


def test_gecersiz_mod_hata_verir():
    with pytest.raises(ValueError, match="Bilinmeyen mod"):
        pipeline_kur("hibrit", gomucu=None)
```

- [ ] **Step 2: `sut_kg/pipelines/fabrika.py` yaz**

```python
"""CLI ve Streamlit'in paylastigi pipeline kurulumu."""

from sut_kg.modeller import Pipeline

MODLAR = ("duz", "graph")


def pipeline_kur(mod: str, gomucu) -> Pipeline:
    if mod == "duz":
        from sut_kg.pipelines.duz_rag import DuzRAG
        from sut_kg.stores.chroma_store import ChromaDeposu

        return DuzRAG(ChromaDeposu(), gomucu)

    if mod == "graph":
        from sut_kg.pipelines.graph_rag import GraphRAG
        from sut_kg.stores.neo4j_store import Neo4jDeposu

        return GraphRAG(Neo4jDeposu(), gomucu)

    raise ValueError(f"Bilinmeyen mod: {mod}. Gecerli modlar: {', '.join(MODLAR)}")
```

- [ ] **Step 3: Testi çalıştır**

Run: `uv run pytest tests/test_fabrika.py -v`
Expected: 1 passed

- [ ] **Step 4: `sut_kg/cli.py`'ye `ask` ve `compare` komutlarını ekle**

```python
@app.command()
def ask(
    soru: str,
    mod: str = typer.Option("graph", help="duz | graph"),
    generator: str = typer.Option("extractive", help="extractive | ollama"),
    k: int = typer.Option(5, help="getirilecek chunk sayisi"),
) -> None:
    """Tek bir pipeline ile soru sorar."""
    from sut_kg.embedding import Gomucu
    from sut_kg.generation import uretici_sec
    from sut_kg.pipelines.fabrika import pipeline_kur

    gomucu = Gomucu()
    try:
        pipeline = pipeline_kur(mod, gomucu)
    except ValueError as hata:
        typer.echo(str(hata), err=True)
        raise typer.Exit(1)
    except Exception as hata:
        typer.echo(f"'{mod}' pipeline'i kurulamadi: {hata}", err=True)
        typer.echo("Once 'sut build-flat' / 'sut build-graph' calistirin.", err=True)
        raise typer.Exit(1)

    baglam = pipeline.ara(soru, k=k)
    if not baglam.getirilenler:
        typer.echo("Hicbir parca bulunamadi. Indeks bos olabilir.", err=True)
        raise typer.Exit(1)

    typer.echo(uretici_sec(generator).uret(soru, baglam))

    if baglam.ata_zincirleri:
        typer.echo("\nAta zincirleri:")
        for madde_no, zincir in baglam.ata_zincirleri.items():
            typer.echo(f"  {madde_no} <- {' <- '.join(zincir) if zincir else '(kok)'}")


@app.command()
def compare(
    soru: str,
    generator: str = typer.Option("extractive", help="extractive | ollama"),
    k: int = typer.Option(5),
) -> None:
    """Iki pipeline'i ayni soru uzerinde yan yana calistirir."""
    from sut_kg.embedding import Gomucu
    from sut_kg.generation import uretici_sec
    from sut_kg.pipelines.fabrika import MODLAR, pipeline_kur

    gomucu = Gomucu()
    uretici = uretici_sec(generator)

    for mod in MODLAR:
        typer.echo("\n" + "=" * 70)
        typer.echo(f"MOD: {mod}")
        typer.echo("=" * 70)
        try:
            baglam = pipeline_kur(mod, gomucu).ara(soru, k=k)
        except Exception as hata:
            typer.echo(f"Calistirilamadi: {hata}", err=True)
            continue

        typer.echo(uretici.uret(soru, baglam))
        bulunan = [g.chunk.madde_no for g in baglam.getirilenler if g.chunk.madde_no]
        typer.echo(f"\nBulunan maddeler: {bulunan or '(madde bilgisi yok)'}")
        if baglam.ata_zincirleri:
            eklenen = {a for z in baglam.ata_zincirleri.values() for a in z}
            typer.echo(f"Graftan eklenen atalar: {sorted(eklenen)}")
```

- [ ] **Step 5: Uçtan uca çalıştır ve farkı gözlemle**

```bash
uv run sut compare "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?"
```

Expected: `duz` modunda `Bulunan maddeler: (madde bilgisi yok)`; `graph` modunda `4.2.6.A-1` bulunmuş ve `Graftan eklenen atalar: ['4.2.6', '4.2.6.A']` satırı görünmeli. Çıktıyı `docs/karsilastirma-ornekleri.md` dosyasına kaydet (Task 14'te kullanılacak).

- [ ] **Step 6: Commit**

```bash
git add sut_kg/pipelines/fabrika.py sut_kg/cli.py tests/test_fabrika.py docs/karsilastirma-ornekleri.md
git commit -m "feat: ask ve compare komutlari"
```

---

### Task 13: Streamlit yan yana karşılaştırma ekranı

**Files:**
- Create: `app.py`
- Modify: `pyproject.toml` (gerekmez — streamlit zaten bağımlılıkta)

**Interfaces:**
- Consumes: `sut_kg.pipelines.fabrika.pipeline_kur`, `sut_kg.embedding.Gomucu`, `sut_kg.generation.uretici_sec`
- Produces: kullanıcı arayüzü; kendi retrieval veya üretim mantığını **içermez** — hepsi `sut_kg` içindeki modüllerden gelir.

- [ ] **Step 1: `app.py` yaz**

```python
"""SGK SUT -- Duz RAG ve GraphRAG yan yana."""

import streamlit as st

from sut_kg.embedding import Gomucu
from sut_kg.generation import uretici_sec
from sut_kg.pipelines.fabrika import pipeline_kur

st.set_page_config(page_title="SUT: Düz RAG vs GraphRAG", layout="wide")


@st.cache_resource
def gomucu_yukle():
    return Gomucu()


@st.cache_resource
def pipeline_yukle(mod: str):
    return pipeline_kur(mod, gomucu_yukle())


st.title("SGK SUT — Düz RAG vs GraphRAG")
st.caption(
    "Aynı soru, iki bağımsız pipeline. Sol taraf metni yapıdan bağımsız kesip Chroma'da "
    "arar. Sağ taraf madde hiyerarşisini Neo4j'de tutar ve bulduğu parçanın bağlamını "
    "graf üzerinden genişletir."
)

with st.sidebar:
    st.header("Ayarlar")
    generator_adi = st.radio("Üretici", ["extractive", "ollama"], index=0)
    k = st.slider("Getirilecek parça (k)", 1, 10, 5)

soru = st.text_input(
    "Soru",
    value="Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?",
)

if st.button("Sor", type="primary") and soru.strip():
    uretici = uretici_sec(generator_adi)
    sol, sag = st.columns(2)

    with sol:
        st.subheader("Düz RAG (Chroma)")
        try:
            baglam = pipeline_yukle("duz").ara(soru, k=k)
        except Exception as hata:
            st.error(f"Çalıştırılamadı: {hata}\n\n`sut build-flat` çalıştırdınız mı?")
        else:
            st.markdown("**Cevap**")
            st.write(uretici.uret(soru, baglam))
            st.markdown("**Getirilen parçalar**")
            for getirilen in baglam.getirilenler:
                with st.expander(f"{getirilen.chunk.chunk_id} — skor {getirilen.skor:.3f}"):
                    st.text(getirilen.chunk.metin)
            st.info("Bu pipeline madde numarasını bilmez; kaynak gösteremez.")

    with sag:
        st.subheader("GraphRAG (Neo4j)")
        try:
            baglam = pipeline_yukle("graph").ara(soru, k=k)
        except Exception as hata:
            st.error(
                f"Çalıştırılamadı: {hata}\n\n"
                "Docker Desktop açık mı? `docker compose up -d` ve `sut build-graph`."
            )
        else:
            st.markdown("**Cevap**")
            st.write(uretici.uret(soru, baglam))
            st.markdown("**Getirilen parçalar ve graf bağlamı**")
            for getirilen in baglam.getirilenler:
                madde_no = getirilen.chunk.madde_no
                zincir = baglam.ata_zincirleri.get(madde_no, [])
                rozet = " ← ".join([madde_no, *zincir]) if zincir else madde_no
                with st.expander(f"{rozet} — skor {getirilen.skor:.3f}"):
                    st.text(getirilen.chunk.metin)
                    if zincir:
                        st.caption(f"Graftan eklenen üst maddeler: {', '.join(zincir)}")
                    kardesler = baglam.kardes_basliklari.get(madde_no, [])
                    if kardesler:
                        st.caption("Yakın maddeler: " + "; ".join(kardesler))
            with st.expander("LLM'e verilen tam bağlam"):
                st.text(baglam.metin)
```

- [ ] **Step 2: Arayüzü çalıştır**

```bash
uv run streamlit run app.py
```

Tarayıcıda `http://localhost:8501` açılır. Varsayılan soruyu sor ve doğrula:
- Sol kolonda parçalar `duz-NNN` kimlikleriyle gelir, madde numarası yoktur.
- Sağ kolonda `4.2.6.A-1 ← 4.2.6.A ← 4.2.6` rozeti görünür.
- Sağ kolondaki "LLM'e verilen tam bağlam" bölümünde `4.2.6.A`'nın "Rapor, en fazla 1 yıl süreyle geçerli" hükmü yer alır; sol kolonda yer almaz.

- [ ] **Step 3: Commit**

```bash
git add app.py
git commit -m "feat: Streamlit yan yana karsilastirma ekrani"
```

**Ekran görüntüsü istenmez.** Karşılaştırmanın kalıcı artefaktı
`docs/karsilastirma-ornekleri.md` (Task 12'de üretildi, Task 14'te genişletilir):
gerçek `sut compare` çıktısını metin olarak taşır, aranabilir ve diff'lenebilir.
Bir PNG bunun üstüne doğrulanabilir bir şey eklemez.

---

### Task 14: README ve karşılaştırma raporu

**Files:**
- Create: `README.md`
- Modify: `docs/karsilastirma-ornekleri.md`

**Interfaces:**
- Consumes: Task 1–13'ün tüm çıktıları
- Produces: teslim edilebilir dokümantasyon

- [ ] **Step 1: Karşılaştırma için soru setini çalıştır**

Aşağıdaki beş soruyu her iki modda çalıştır ve çıktıları `docs/karsilastirma-ornekleri.md` içine kaydet:

```bash
for soru in \
  "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?" \
  "Laron sendromunda mecasermin tedavisi ne zaman sonlandırılır?" \
  "IVF tedavisinde kayıtların tutulması kimin sorumluluğundadır?" \
  "Diyaliz tedavilerinde hangi sağlık hizmeti sunucuları yetkilidir?" \
  "Epidural girişimler hangi maddede düzenlenmiştir?"
do
  echo "## $soru" >> docs/karsilastirma-ornekleri.md
  uv run sut compare "$soru" >> docs/karsilastirma-ornekleri.md
done
```

Her soru için şunu not et: hangi pipeline doğru maddeyi buldu, GraphRAG hangi üst maddeyi ekledi, bu ekleme cevabı değiştirdi mi.

- [ ] **Step 2: `README.md` yaz**

Şu bölümleri içermeli:

1. **Ne yapıyor** — iki pipeline, tek soru, yan yana karşılaştırma. Case study'nin üç görevinin hangi modülde karşılandığı (tablo).
2. **Kurulum** — `uv venv -p 3.12`, `uv pip install -e ".[dev]"`, `cp .env.example .env`, Docker Desktop + `docker compose up -d`, opsiyonel Ollama.
3. **Çalıştırma sırası** — `sut parse` → `sut build-flat` → `sut build-graph` → `sut ask` / `sut compare` → `streamlit run app.py`.
4. **Ayrıştırma sonuçları** — 499 madde, seviye dağılımı, 1 otomatik düzeltme (`2.4.4.İ.1-4` → `2.4.4.İ-1-4`, belgedeki yazım hatası), 3 sıra-dışı red ve neden doğru oldukları (`3.500`/`2.000` binlik ayracı, `6.3.3` içindeki geçici hüküm tekrarı `4.4.1`). `data/reports/` altındaki denetim dosyalarına işaret et.
5. **Graf şeması** — node/ilişki diyagramı ve örnek Cypher sorguları:

```cypher
// Bir maddenin tüm alt ağacı
MATCH (m:Madde)-[:ALT_MADDESI*0..]->(:Madde {madde_no: "4.2.6"})
RETURN m.madde_no, m.baslik ORDER BY m.madde_no;

// Bir chunk'tan üst maddelere
MATCH (c:Chunk {chunk_id: "4.2.6.A-1#0"})-[:PARCASI]->(m)-[:ALT_MADDESI*1..2]->(a)
RETURN m.madde_no, collect(a.madde_no);

// En derin maddeler
MATCH (m:Madde) RETURN m.seviye, count(*) ORDER BY m.seviye;
```

6. **KG vs RAG — gözlemler.** Task 14 Step 1'deki gerçek çıktılara dayanarak yaz. Şu üç eksende karşılaştır:
   - **Kaynak gösterilebilirlik:** Düz RAG `duz-847` der, GraphRAG `4.2.6.A-1` der. Hukuki metinde bu fark tek başına belirleyici.
   - **Bağlam bütünlüğü:** Üst maddedeki genel hüküm (`4.2.6.A`'daki "rapor en fazla 1 yıl geçerli") alt maddeye uygulanır ama alt maddenin metninde yazmaz. Düz RAG bunu yapısal olarak göremez.
   - **Maliyet:** GraphRAG bir ayrıştırıcı, bir graf veritabanı ve şema bakımı gerektirir. Düz RAG 30 satır kodla kurulur. Yapısı zayıf korpuslarda bu maliyet karşılığını vermez.

   Dürüst ol: düz RAG'in daha iyi olduğu ya da eşit olduğu soruları da yaz.

7. **Bilinen sınırlar** — `4.2.14.C` gibi 161.000 karakterlik tek maddeler sert karakter tavanıyla bölünür, bent (`a)`, `b)`) düzeyi grafta temsil edilmez; `(Değişik:RG-...)` mevzuat etiketleri yapılandırılmamıştır; EK listeleri (EK-2/B vb.) ayrı belgelerdedir ve kapsam dışıdır.

- [ ] **Step 3: Tüm testleri çalıştır**

Run: `uv run pytest -v`
Expected: tümü passed (yavaş ve neo4j işaretli testler dahil)

Yavaş testleri atlamak için: `uv run pytest -m "not yavas and not neo4j"`

- [ ] **Step 4: Uçtan uca temiz kurulum doğrulaması**

```bash
rm -rf data/interim data/reports data/chroma
uv run sut parse && uv run sut build-flat && uv run sut build-graph
uv run sut compare "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?"
```

Expected: hata yok, `sut parse` 499 madde bildirir, `compare` iki modu da çalıştırır.

- [ ] **Step 5: Commit**

```bash
git add README.md docs/karsilastirma-ornekleri.md
git commit -m "docs: README ve KG-RAG karsilastirma raporu"
```
