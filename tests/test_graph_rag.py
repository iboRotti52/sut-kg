import numpy as np
from neo4j.exceptions import CypherSyntaxError

from sut_kg.modeller import Chunk, Madde
from sut_kg.pipelines.graph_rag import GraphRAG

CEKIRDEK = Chunk("4.2.6.A-1#0", "4.2.6.A-1 - Çocuklarda somatropin\n(1) Uzman izler.", 0, "4.2.6.A-1", "Çocuklarda somatropin")
IKINCI = Chunk("4.2.6.A-1#1", "Kemik yaşı değerlendirilir.", 1, "4.2.6.A-1", "Çocuklarda somatropin")
ATA = Madde("4.2.6.A", "Büyüme bozuklukları", "4.2.6.A - Büyüme bozuklukları\nRapor bir yıl geçerlidir.", "4.2.6", 4, 100)
KARDES = Madde("4.2.6.A-2", "Erişkin", "4.2.6.A-2 - Erişkinlerde somatropin", "4.2.6.A", 5, 102)
CYPHER = "MATCH (m:Madde) WHERE m.madde_no IN $madde_nolari RETURN DISTINCT m.madde_no AS madde_no, m.baslik AS baslik, m.ham_metin AS ham_metin, m.ust_madde_no AS ust_madde_no, m.seviye AS seviye, m.sayfa AS sayfa LIMIT $limit"


class SahteCypherUretici:
    def __init__(self): self.cagrilar = []
    def uret(self, soru, madde_nolari):
        self.cagrilar.append((soru, madde_nolari))
        return CYPHER

    def duzelt(self, soru, madde_nolari, onceki_cypher, neo4j_hatasi):
        self.cagrilar.append(("duzelt", soru, madde_nolari, onceki_cypher, neo4j_hatasi))
        return CYPHER + " "


class SahteDepo:
    def __init__(self, sonuclar=None, graf_sonuclari=None):
        self._sonuclar = sonuclar if sonuclar is not None else [(CEKIRDEK, 0.91)]
        self._graf = graf_sonuclari if graf_sonuclari is not None else [ATA, KARDES]
        self.cypher_cagrisi = None
    def benzer_chunklar(self, vektor, k=5): return self._sonuclar[:k]
    def cypher_ile_maddeleri_getir(self, cypher, madde_nolari, limit):
        self.cypher_cagrisi = (cypher, madde_nolari, limit)
        return self._graf[:limit]


class SahteGomucu:
    def soruyu_gom(self, soru): return np.zeros(768)


def _pipeline(depo=None, uretici=None, **kwargs):
    return GraphRAG(depo or SahteDepo(), SahteGomucu(), cypher_uretici=uretici or SahteCypherUretici(), **kwargs)


def test_soru_ve_vektor_cekirdegi_text_to_cypher_a_verilir():
    depo, uretici = SahteDepo(), SahteCypherUretici()
    baglam = _pipeline(depo, uretici).ara("Raporu kim düzenler?")
    assert uretici.cagrilar == [("Raporu kim düzenler?", ["4.2.6.A-1"])]
    assert depo.cypher_cagrisi == (CYPHER, ["4.2.6.A-1"], 20)
    assert baglam.cypher_sorgusu == CYPHER


def test_modelin_sectigi_graf_maddeleri_baglama_eklenir():
    baglam = _pipeline().ara("soru")
    assert "Rapor bir yıl geçerlidir" in baglam.metin
    assert "Erişkinlerde somatropin" in baglam.metin
    assert baglam.graf_maddeleri == ["4.2.6.A", "4.2.6.A-2"]


def test_cekirdek_chunk_her_zaman_korunur():
    baglam = _pipeline(baglam_tavani=20).ara("soru")
    assert "Uzman izler" in baglam.metin
    assert baglam.graf_maddeleri == []


def test_genisletme_kapaliyken_ollama_ve_cypher_cagrilmaz():
    depo, uretici = SahteDepo(), SahteCypherUretici()
    baglam = _pipeline(depo, uretici).ara("soru", graf_genislet=False)
    assert uretici.cagrilar == []
    assert depo.cypher_cagrisi is None
    assert "Uzman izler" in baglam.metin
    assert baglam.cypher_sorgusu is None


def test_ayni_maddenin_chunklari_sira_sirasina_birlestirilir():
    depo = SahteDepo(sonuclar=[(IKINCI, 0.92), (CEKIRDEK, 0.91)], graf_sonuclari=[])
    baglam = _pipeline(depo).ara("soru", k=2)
    assert baglam.metin.index("Uzman izler") < baglam.metin.index("Kemik yaşı")


def test_graf_sonucunda_cekirdek_madde_tekrar_edilmez():
    ayni = Madde("4.2.6.A-1", "aynı", "tekrar edilmemeli", "4.2.6.A", 5, 101)
    baglam = _pipeline(SahteDepo(graf_sonuclari=[ayni, ATA])).ara("soru")
    assert "tekrar edilmemeli" not in baglam.metin
    assert baglam.graf_maddeleri == ["4.2.6.A"]


def test_graf_sonuc_tavani_depo_cagrisina_gecer():
    depo = SahteDepo()
    _pipeline(depo, graf_sonuc_tavani=7).ara("soru")
    assert depo.cypher_cagrisi[2] == 7


def test_neo4j_sozdizimi_hatasi_duzelttirilir():
    class IlkindeHataVerenDepo(SahteDepo):
        def __init__(self):
            super().__init__()
            self.deneme = 0

        def cypher_ile_maddeleri_getir(self, cypher, madde_nolari, limit):
            self.deneme += 1
            if self.deneme == 1:
                raise CypherSyntaxError("bozuk sorgu")
            return [ATA]

    depo, uretici = IlkindeHataVerenDepo(), SahteCypherUretici()
    baglam = _pipeline(depo, uretici).ara("soru")
    assert depo.deneme == 2
    assert uretici.cagrilar[1][0] == "duzelt"
    assert baglam.graf_maddeleri == ["4.2.6.A"]


def test_neo4j_sozdizimi_hatasi_iki_kez_duzelttirilebilir():
    class IkiKezHataVerenDepo(SahteDepo):
        def __init__(self):
            super().__init__()
            self.deneme = 0

        def cypher_ile_maddeleri_getir(self, cypher, madde_nolari, limit):
            self.deneme += 1
            if self.deneme < 3:
                raise CypherSyntaxError("bozuk sorgu")
            return [ATA]

    depo, uretici = IkiKezHataVerenDepo(), SahteCypherUretici()
    baglam = _pipeline(depo, uretici).ara("soru")
    assert depo.deneme == 3
    assert [cagri[0] for cagri in uretici.cagrilar] == ["soru", "duzelt", "duzelt"]
    assert baglam.graf_maddeleri == ["4.2.6.A"]
