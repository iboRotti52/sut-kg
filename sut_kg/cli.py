"""SUT KG & RAG komut satiri arayuzu."""

import csv
from collections import Counter

import typer

from sut_kg import config

app = typer.Typer(help="SGK SUT Knowledge Graph & RAG araclari")


@app.callback()
def _ana() -> None:
    """SGK SUT Knowledge Graph & RAG araclari."""
    # Typer, tek komutlu uygulamalari alt komut adi gerektirmeden calistirir
    # (ornegin "sut parse" yerine "sut"); bu callback bu davranisi engeller,
    # cunku ileriki task'lar bu cli'ya baska komutlar da ekleyecek.


@app.command()
def parse() -> None:
    """PDF'i ayristirip maddeleri, red raporunu ve duzeltme raporunu yazar."""
    from sut_kg.extract import metni_cikar
    from sut_kg.parse import maddeleri_ayristir, maddeleri_yaz

    if not config.HAM_PDF.exists():
        typer.echo(f"Kaynak PDF bulunamadi: {config.HAM_PDF}", err=True)
        typer.echo(
            "Bu proje SGK Saglik Uygulama Tebligi'nin (SUT) PDF'ini bekler. "
            "Telif/dagitim nedeniyle PDF repoda tutulmuyor.",
            err=True,
        )
        typer.echo(
            "SUT PDF'ini SGK/Resmi Gazete kaynagindan edinip su yola kopyalayin:\n"
            f"  {config.HAM_PDF}\n"
            "Ardindan 'uv run sut parse' komutunu tekrar calistirin.",
            err=True,
        )
        raise typer.Exit(1)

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


@app.command()
def ask(
    soru: str,
    mod: str = typer.Option("graph", help="duz | graph"),
    generator: str = typer.Option("extractive", help="extractive | ollama"),
    k: int = typer.Option(5, help="getirilecek chunk sayisi"),
    graph_genislet: bool = typer.Option(
        False,
        "--graph-genislet/--graph-genisletme",
        help="Text-to-Cypher graf genisletmesini acar; Ollama gerektirir.",
    ),
) -> None:
    """Tek bir pipeline ile soru sorar."""
    from sut_kg.embedding import Gomucu
    from sut_kg.generation import uretici_sec
    from sut_kg.pipelines.fabrika import pipeline_kur

    try:
        uretici = uretici_sec(generator)
    except ValueError as hata:
        typer.echo(str(hata), err=True)
        raise typer.Exit(1)

    gomucu = Gomucu()
    try:
        pipeline = pipeline_kur(mod, gomucu)
    except ValueError as hata:
        typer.echo(str(hata), err=True)
        raise typer.Exit(1)
    except Exception as hata:
        typer.echo(f"'{mod}' pipeline'i kurulamadi: {hata}", err=True)
        typer.echo(
            "Indeksi olusturdugunuzu; graph modu icin Neo4j ve Ollama'nin "
            "calistigini kontrol edin.",
            err=True,
        )
        raise typer.Exit(1)

    try:
        if mod == "graph":
            baglam = pipeline.ara(soru, k=k, graf_genislet=graph_genislet)
        else:
            baglam = pipeline.ara(soru, k=k)
    except Exception as hata:
        typer.echo(f"Sorgulama basarisiz: {hata}", err=True)
        if mod == "graph":
            typer.echo("Neo4j, Ollama ve text-to-Cypher modelini kontrol edin.", err=True)
        raise typer.Exit(1)
    if not baglam.getirilenler:
        typer.echo("Hicbir parca bulunamadi. Indeks bos olabilir.", err=True)
        raise typer.Exit(1)

    # Uretim, retrieval'dan ayri bir hata kaynagidir (ornegin Ollama surec
    # ortasinda olurse). Patlarsa hesaplanmis retrieval sonucunu kaybetmeyelim.
    uretim_hatasi = False
    try:
        typer.echo(uretici.uret(soru, baglam))
    except Exception as hata:
        uretim_hatasi = True
        typer.echo(f"Uretim basarisiz ({uretici.ad}): {hata}", err=True)
        typer.echo("Getirilen parcalar (uretim olmadan):", err=True)
        for sira, getirilen in enumerate(baglam.getirilenler, start=1):
            etiket = getirilen.chunk.madde_no or getirilen.chunk.chunk_id
            typer.echo(f"  [{sira}] {etiket}  (skor {getirilen.skor:.2f})", err=True)

    if baglam.graf_maddeleri:
        typer.echo(f"\nText-to-Cypher ile eklenen maddeler: {baglam.graf_maddeleri}")
    if baglam.cypher_sorgusu:
        typer.echo(f"\nUretilen Cypher:\n{baglam.cypher_sorgusu}")

    if uretim_hatasi:
        raise typer.Exit(1)


@app.command()
def compare(
    soru: str,
    generator: str = typer.Option("extractive", help="extractive | ollama"),
    k: int = typer.Option(5),
    graph_genislet: bool = typer.Option(
        False,
        "--graph-genislet/--graph-genisletme",
        help="Graph modunda text-to-Cypher genisletmesini acar; Ollama gerektirir.",
    ),
) -> None:
    """Iki pipeline'i ayni soru uzerinde yan yana calistirir."""
    from sut_kg.embedding import Gomucu
    from sut_kg.generation import uretici_sec
    from sut_kg.pipelines.fabrika import MODLAR, pipeline_kur

    try:
        uretici = uretici_sec(generator)
    except ValueError as hata:
        typer.echo(str(hata), err=True)
        raise typer.Exit(1)

    gomucu = Gomucu()

    for mod in MODLAR:
        typer.echo("\n" + "=" * 70)
        typer.echo(f"MOD: {mod}")
        typer.echo("=" * 70)
        try:
            pipeline = pipeline_kur(mod, gomucu)
            if mod == "graph":
                baglam = pipeline.ara(soru, k=k, graf_genislet=graph_genislet)
            else:
                baglam = pipeline.ara(soru, k=k)
        except Exception as hata:
            typer.echo(f"Calistirilamadi: {hata}", err=True)
            continue

        # Uretim de kendi basina patlayabilir (ornegin Ollama surec ortasinda
        # olurse). Bunu ayri sarmalamak iki seyi garanti eder: (1) bu modun
        # hesaplanmis retrieval sonucu ekrana yine de basilir, (2) bir modun
        # uretim hatasi digerini dusurmez -- dongu devam eder.
        try:
            typer.echo(uretici.uret(soru, baglam))
        except Exception as hata:
            typer.echo(f"Uretim basarisiz ({uretici.ad}): {hata}", err=True)
            typer.echo("(retrieval sonucu asagida korunuyor)", err=True)

        bulunan = [g.chunk.madde_no for g in baglam.getirilenler if g.chunk.madde_no]
        typer.echo(f"\nBulunan maddeler: {bulunan or '(madde bilgisi yok)'}")
        if baglam.graf_maddeleri:
            typer.echo(f"Text-to-Cypher ile eklenen maddeler: {baglam.graf_maddeleri}")
        if baglam.cypher_sorgusu:
            typer.echo(f"Uretilen Cypher:\n{baglam.cypher_sorgusu}")


if __name__ == "__main__":
    app()
