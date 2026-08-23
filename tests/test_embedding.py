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
