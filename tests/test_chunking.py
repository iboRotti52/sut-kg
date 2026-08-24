import pytest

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


# --- Bulgu I1 Regresyon Testleri: kuyruktaki dejenere chunk'lar ---


def test_duz_son_chunk_haric_hicbiri_overlaptan_kisa_degil():
    """Regresyon (I1): ilerleme tabani max(1, ...) oldugu icin metnin sonunda
    len(parca) overlap'in altina dusuyor, adim 1 karaktere iniyor ve her karakter
    icin bir chunk uretiliyordu ('rer.', 'er.', 'r.', '.'). Son chunk disinda
    hicbir chunk DUZ_CHUNK_OVERLAP'tan kisa olamaz."""
    metin = ("Bu bir cümledir ve yeterince uzundur. " * 200) + "kuyruk artığı"

    chunklar = duz_chunkla(metin)

    assert len(chunklar) > 1
    for chunk in chunklar[:-1]:
        assert len(chunk.metin) >= config.DUZ_CHUNK_OVERLAP, (
            f"{chunk.chunk_id} yalnizca {len(chunk.metin)} karakter: "
            f"{chunk.metin!r} -- dejenere kuyruk chunk'i"
        )


def test_duz_kuyrukta_tekrar_eden_chunk_uretmez():
    """Regresyon (I1): dongu metnin sonuna varinca kesilmeli; aksi halde ayni
    kuyruk metni kayarak onlarca kez tekrar chunk'lanir."""
    # 1500 karakter, cumle siniri yok -> saf kaydirma davranisi.
    # Her 6 karakterde benzersiz bir isaretci var, boylece tekrar tespit edilebilir.
    metin = "".join(f"[{i:04d}]" for i in range(250))

    chunklar = duz_chunkla(metin)

    # 800 boyut / 700 adim: iki chunk yeterli.
    assert len(chunklar) == 2
    assert len({c.metin for c in chunklar}) == len(chunklar)


def test_duz_kisa_metin_tek_chunk():
    """Metin tek chunk'a sigiyorsa tam olarak bir chunk uretilir."""
    chunklar = duz_chunkla("Kısa bir metin.")
    assert len(chunklar) == 1
    assert chunklar[0].metin == "Kısa bir metin."


@pytest.mark.yavas
@pytest.mark.skipif(not config.METIN.exists(), reason="data/interim/sut.txt yok ('sut parse' gerekir)")
def test_duz_gercek_korpus_dejenere_chunk_uretmez():
    """Regresyon (I1): gercek SUT metninde 1871 chunk'in 100'u (%5.3) tek-birkac
    karakterlik copten olusuyordu. Duzeltmeden sonra toplam ~1771 ve 0 dejenere."""
    metin = config.METIN.read_text(encoding="utf-8")

    chunklar = duz_chunkla(metin)

    dejenere = [c for c in chunklar[:-1] if len(c.metin) < config.DUZ_CHUNK_OVERLAP]
    assert dejenere == [], f"{len(dejenere)} dejenere chunk: {[c.metin for c in dejenere[:5]]}"
    assert 1700 <= len(chunklar) <= 1800, f"beklenmeyen chunk sayisi: {len(chunklar)}"
