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
