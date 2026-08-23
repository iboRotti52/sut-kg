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


def test_duz_metin_atlmyor():
    # Regresyon: cümle sınırına yaslanma sırasında metin atılmasın
    # Her cümleye benzersiz işaretçi koy
    metinler = []
    for i in range(50):
        metinler.append(f"Cümle {i}: " + "söz " * 100 + ". ")
    metin = "".join(metinler)

    chunklar = duz_chunkla(metin)
    yeniden_birles = "".join(c.metin for c in chunklar)

    # Orjinal metinde tüm "Cümle N:" işaretçileri olmalı
    for i in range(50):
        assert f"Cümle {i}:" in metin
        assert f"Cümle {i}:" in yeniden_birles, f"Cümle {i} atıldı!"


def test_madde_baslik_bir_kez_gecmeli():
    # Regresyon: ham_metin başlıkla başlarsa başlık tekrarlanmasın
    ham = "4.2.6 - Baslik\n(1) İçerik 1\n(2) İçerik 2"
    chunklar = madde_chunkla([_madde("4.2.6", ham, baslik="Baslik")])

    # Her chunk'ta "4.2.6" ve "Baslik" tam olarak bir kez geçmeli
    for chunk in chunklar:
        assert chunk.metin.count("4.2.6") == 1, f"4.2.6 {chunk.metin.count('4.2.6')} kez geçti"
        assert chunk.metin.count("Baslik") == 1, f"Baslik {chunk.metin.count('Baslik')} kez geçti"


def test_uzun_madde_bölünmüş_gövdesiz_olmaz():
    # Regresyon: bölünen uzun maddede hiçbir chunk gövdesiz (yalnızca başlık) olmaz
    ham = "4.2.6 - Baslik\n" + "\n".join(f"({i}) " + "soz " * 250 for i in range(1, 10))
    chunklar = madde_chunkla([_madde("4.2.6", ham, baslik="Baslik")])

    for chunk in chunklar:
        satirlar = chunk.metin.split("\n")
        assert len(satirlar) >= 2, f"Chunk gövdesi olmayan: {chunk.metin[:50]}"
        govde = "\n".join(satirlar[1:])
        assert govde.strip(), f"Govde boş: {chunk.metin[:80]}"


def test_govdesi_olmayan_madde_bir_chunk_uretir():
    # Regresyon: ham_metin başlıktan ibaret ise tek başlık chunk üret
    ham = "4.2.6 - Baslik"
    chunklar = madde_chunkla([_madde("4.2.6", ham, baslik="Baslik")])

    assert len(chunklar) == 1
    assert chunklar[0].chunk_id == "4.2.6#0"
    assert "4.2.6 - Baslik" in chunklar[0].metin


def test_turkce_harfli_madde_baslik_tekrarı_yok():
    # Regresyon: Türkçe harfleri (Ç, Ğ, İ, Ö, Ş, Ü) içeren madde numaralarında başlık tekrarı olmasın
    # Gerçek veri: 1.5.1.Ç, 2.4.4.Ç, 2.4.4.Ğ vb.
    ham_turkce = "2.4.4.Ç - Ekstrakorporeal fotoferez tedavisi\n(1) İçerik başı\n(2) İçerik sonu"
    chunklar = madde_chunkla([_madde("2.4.4.Ç", ham_turkce, baslik="Ekstrakorporeal fotoferez tedavisi")])
    
    for chunk in chunklar:
        # Başlık satırı ve gövde ayrı kısımlarda olmalı
        satirlar = chunk.metin.split("\n")
        assert len(satirlar) >= 2, f"Chunk gövdesi olmayan: {chunk.metin[:50]}"
        
        baslik_satiri = satirlar[0]
        govde = "\n".join(satirlar[1:])
        
        # Başlık satırı gövdede tekrar etmemeli
        assert baslik_satiri not in govde, f"Başlık {baslik_satiri} gövdede tekrar: {govde[:80]}"
