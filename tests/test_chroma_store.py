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
