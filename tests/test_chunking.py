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
