import pytest

from sut_kg.pipelines.fabrika import pipeline_kur


def test_gecersiz_mod_hata_verir():
    with pytest.raises(ValueError, match="Bilinmeyen mod"):
        pipeline_kur("hibrit", gomucu=None)
