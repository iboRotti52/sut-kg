import pytest

import sut_kg.text_to_cypher as modul
from sut_kg.text_to_cypher import (
    TextToCypherUretici,
    cypher_dogrula,
    cypher_parametrelerini_duzelt,
    cypher_temizle,
    cypher_yol_ifadesini_duzelt,
)

GECERLI = """MATCH (cekirdek:Madde)-[:ALT_MADDESI]->(m:Madde)
WHERE cekirdek.madde_no IN $madde_nolari
RETURN DISTINCT m.madde_no AS madde_no, m.baslik AS baslik,
m.ham_metin AS ham_metin, m.ust_madde_no AS ust_madde_no,
m.seviye AS seviye, m.sayfa AS sayfa
LIMIT $limit"""


def test_markdown_cypher_sarmali_temizlenir():
    assert cypher_temizle(f"```cypher\n{GECERLI};\n```") == GECERLI


def test_dusunme_blogundan_sonraki_cypher_ayiklanir():
    yanit = f"<think>Bir yol secmeliyim.</think>\nSorgu:\n```cypher\n{GECERLI}\n```"
    assert cypher_temizle(yanit) == GECERLI


def test_gecerli_salt_okunur_sorgu_kabul_edilir():
    cypher_dogrula(GECERLI)


def test_ayni_cekirdek_listesi_literalden_parametreye_cevrilir():
    sorgu = GECERLI.replace("$madde_nolari", '["4.2.6", "4.2.7"]')
    assert cypher_parametrelerini_duzelt(sorgu, ["4.2.6", "4.2.7"]) == GECERLI


def test_farkli_literal_liste_parametreye_cevrilmez():
    sorgu = GECERLI.replace("$madde_nolari", '["4.2.6"]')
    assert cypher_parametrelerini_duzelt(sorgu, ["4.2.7"]) == sorgu


def test_where_ile_yazilan_yol_match_ifadesine_cevrilir():
    sorgu = GECERLI.replace(
        "MATCH (cekirdek:Madde)-[:ALT_MADDESI]->(m:Madde)",
        "MATCH (cekirdek:Madde)\nMATCH (m:Madde)\nWHERE (m)-[:ALT_MADDESI*1..3]->(cekirdek)",
    )
    duzeltilmis = cypher_yol_ifadesini_duzelt(sorgu)
    assert "MATCH (m:Madde)-[:ALT_MADDESI*1..3]->(cekirdek)" in duzeltilmis
    assert "WHERE (m)-" not in duzeltilmis


def test_where_ile_yazilan_ters_yol_match_ifadesine_cevrilir():
    sorgu = GECERLI.replace(
        "MATCH (cekirdek:Madde)-[:ALT_MADDESI]->(m:Madde)",
        "MATCH (cekirdek:Madde)\nMATCH (m:Madde)\nWHERE (cekirdek)-[:ALT_MADDESI*1..3]->(m:Madde)",
    )
    duzeltilmis = cypher_yol_ifadesini_duzelt(sorgu)
    assert "MATCH (cekirdek)-[:ALT_MADDESI*1..3]->(m:Madde)" in duzeltilmis
    assert "WHERE (cekirdek)-" not in duzeltilmis


def test_sql_anahtar_kelimeleri_reddedilir():
    with pytest.raises(ValueError, match="salt-okunur"):
        cypher_dogrula(GECERLI.replace("RETURN DISTINCT", "SELECT DISTINCT") + " FROM m")


@pytest.mark.parametrize("sorgu,hata", [
    ("MATCH (m) DELETE m RETURN m LIMIT $limit", "salt-okunur"),
    (GECERLI + "; MATCH (n) RETURN n", "tek Cypher"),
    (GECERLI.replace("$madde_nolari", "['4.2.6']"), "baslangic"),
    (GECERLI.replace("cekirdek", "tohum"), "baslangic"),
    (GECERLI.replace("LIMIT $limit", ""), "LIMIT"),
    (GECERLI.replace("m.sayfa AS sayfa", "m.sayfa"), "sayfa"),
    (GECERLI.replace("[:ALT_MADDESI]", "[:ALT_MADDESI*1..]"), "sinirsiz"),
    (GECERLI.replace("[:ALT_MADDESI]", "[:ALT_MADDESI*0..2]"), "tekrar"),
])
def test_guvensiz_ve_sozlesme_disi_sorgular_reddedilir(sorgu, hata):
    with pytest.raises(ValueError, match=hata):
        cypher_dogrula(sorgu)


def test_prompt_sema_yonunu_ve_parametreleri_anlatir():
    prompt = TextToCypherUretici().prompt_kur("Alt koşullar neler?", ["4.2.6"])
    assert "ALT_MADDESI" in prompt
    assert "cocuktan ebeveyne" in prompt
    assert "$madde_nolari" in prompt
    assert "4.2.6" in prompt


def test_gecersiz_ilk_sorgu_duzelttirilir(monkeypatch):
    class Yanit:
        def __init__(self, metin):
            self._metin = metin

        def raise_for_status(self):
            pass

        def json(self):
            return {"response": self._metin}

    istekler = []
    yanitlar = iter(["MATCH (m) DELETE m", GECERLI])

    def sahte_post(*args, **kwargs):
        istekler.append(kwargs["json"]["prompt"])
        return Yanit(next(yanitlar))

    monkeypatch.setattr(modul.httpx, "post", sahte_post)
    assert TextToCypherUretici().uret("soru", ["4.2.6"]) == GECERLI
    assert len(istekler) == 2
    assert "DOGRULAMA HATASI" in istekler[1]
