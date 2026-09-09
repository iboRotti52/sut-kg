"""Dogal dil sorusunu guvenli, salt-okunur Cypher sorgusuna cevirir."""

import json
import re

import httpx

from sut_kg import config


_YASAK_KOMUTLAR = re.compile(
    r"\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP|ALTER|LOAD\s+CSV|CALL|SHOW|UNION|FOREACH|USE|SELECT|FROM)\b",
    re.IGNORECASE,
)
_GEREKLI_ALANLAR = (
    "madde_no",
    "baslik",
    "ham_metin",
    "ust_madde_no",
    "seviye",
    "sayfa",
)

_SISTEM_TALIMATI = """Sen Neo4j 5 icin Cypher uretiyorsun.
Yalnizca tek bir salt-okunur Cypher sorgusu dondur; aciklama ve markdown yazma.

Graf semasi:
- (:Madde {madde_no, baslik, ham_metin, ust_madde_no, seviye, sayfa})
- (:Chunk {chunk_id, metin, sira, embedding})
- (c:Chunk)-[:PARCASI]->(m:Madde)
- (alt:Madde)-[:ALT_MADDESI]->(ust:Madde)  // ok cocuktan ebeveyne gider

Vektor aramasinin buldugu baslangic maddeleri $madde_nolari parametresindedir.
Baslangic dugumunun degisken adi mutlaka cekirdek olmali ve sorgu su iki satirla
baslamali: MATCH (cekirdek:Madde) ve WHERE cekirdek.madde_no IN $madde_nolari.
RETURN'de dondurulen m, cekirdekten bir graf yolu ile ulasilan sonuc maddesi olmali;
cekirdek uzerinden traversal yapip cekirdegin kendisini sonuc diye dondurme.
Soruya gore uygun graf yolunu sec: ust maddeler, alt maddeler, kardesler veya bunlarin
bir bilesimi olabilir. Sabit bir traversal kalibi kullanma. Sorgu mutlaka baslangic
maddelerine bagli olmali ve $madde_nolari parametresini kullanmali.
Yon ornekleri (aynen kopyalamak zorunda degilsin):
- ust maddeler: (cekirdek)-[:ALT_MADDESI*1..3]->(m)
- alt maddeler: (m)-[:ALT_MADDESI*1..3]->(cekirdek)
- kardesler: (cekirdek)-[:ALT_MADDESI]->(ust)<-[:ALT_MADDESI]-(m)
Yol uzunlugunu 1 veya daha buyukten baslat; *0.. kullanma.
Graf yolunu MATCH kalibinin icinde yaz; yolu ayri bir WHERE satirina koyma.

Sonuc degiskeninin adi m olmali ve RETURN tam olarak su alanlari icermeli:
m.madde_no AS madde_no, m.baslik AS baslik, m.ham_metin AS ham_metin,
m.ust_madde_no AS ust_madde_no, m.seviye AS seviye, m.sayfa AS sayfa
Sonucu DISTINCT yap, anlamli bir siralama kullan ve LIMIT $limit ile bitir.
CREATE, MERGE, DELETE, SET, REMOVE, CALL, LOAD CSV, APOC ve alt sorgu kullanma."""


def cypher_temizle(metin: str) -> str:
    """Modelin olasi markdown sarmalini kaldirir."""
    metin = metin.strip()
    metin = re.sub(r"^<think>.*?</think>\s*", "", metin, flags=re.DOTALL | re.IGNORECASE)
    eslesme = re.search(r"```(?:cypher)?\s*(.*?)\s*```", metin, re.DOTALL | re.IGNORECASE)
    if eslesme:
        metin = eslesme.group(1).strip()
    return metin.removesuffix(";").strip()


def cypher_parametrelerini_duzelt(cypher: str, madde_nolari: list[str]) -> str:
    """Modelin ayni cekirdekleri literal yazmasini guvenle parametreye cevirir."""
    desen = re.compile(
        r"(cekirdek\.madde_no\s+IN\s+)(\[(?:[^\[\]]|\n)*\])",
        re.IGNORECASE,
    )
    eslesme = desen.search(cypher)
    if not eslesme:
        return cypher

    try:
        literal = json.loads(eslesme.group(2))
    except json.JSONDecodeError:
        return cypher

    if literal != madde_nolari:
        return cypher
    return cypher[: eslesme.start(2)] + "$madde_nolari" + cypher[eslesme.end(2) :]


def cypher_yol_ifadesini_duzelt(cypher: str) -> str:
    """`MATCH (m) WHERE (m)-[yol]->(cekirdek)` bicimini gecerli MATCH'e cevirir."""
    desen = re.compile(
        r"MATCH\s*\(\s*m\s*:\s*Madde\s*\)\s*"
        r"WHERE\s*\(\s*m\s*\)"
        r"(\s*-\s*\[[^]]+\]\s*->\s*\(\s*cekirdek\s*\))",
        re.IGNORECASE,
    )
    cypher = desen.sub(r"MATCH (m:Madde)\1", cypher)
    ters_desen = re.compile(
        r"MATCH\s*\(\s*m\s*:\s*Madde\s*\)\s*"
        r"WHERE\s*"
        r"(\(\s*cekirdek\s*\)\s*-\s*\[[^]]+\]\s*->\s*"
        r"\(\s*m\s*(?::\s*Madde)?\s*\))",
        re.IGNORECASE,
    )
    return ters_desen.sub(r"MATCH \1", cypher)


def cypher_dogrula(cypher: str) -> None:
    """Uretilen sorguyu dar bir salt-okunur sozlesmeye hapseder."""
    kod = re.sub(r"'(?:''|\\'|[^'])*'", "''", cypher)
    if not re.match(r"^\s*(MATCH|OPTIONAL\s+MATCH)\b", kod, re.IGNORECASE):
        raise ValueError("Cypher MATCH ile baslamali")
    if ";" in kod:
        raise ValueError("Yalnizca tek Cypher sorgusuna izin verilir")
    if _YASAK_KOMUTLAR.search(kod) or re.search(r"\bAPOC\b", kod, re.IGNORECASE):
        raise ValueError("Cypher salt-okunur olmayan bir komut iceriyor")
    if "$madde_nolari" not in cypher:
        raise ValueError("Cypher baslangic maddelerini kullanmiyor")
    if not re.search(
        r"MATCH\s*\(\s*cekirdek\s*:\s*Madde\s*\)", kod, re.IGNORECASE
    ) or not re.search(
        r"cekirdek\.madde_no\s+IN\s+\$madde_nolari\b", kod, re.IGNORECASE
    ):
        raise ValueError("Cypher baslangic maddelerine bagli degil")
    if re.search(r"\*\s*(?:\d+\s*)?\.\.\s*\]", kod) or re.search(
        r"\[[^]]*\*\s*\]", kod
    ):
        raise ValueError("Cypher sinirsiz degisken uzunluklu yol iceriyor")
    if re.search(r"\*\s*0\s*\.\.", kod):
        raise ValueError("Cypher cekirdek dugumunu sonuc olarak tekrar edebilir")
    if re.search(r"\bWHERE\s*\([^)]*\)\s*[-<]+\s*\[", kod, re.IGNORECASE):
        raise ValueError("Cypher graf yolunu WHERE yerine MATCH icinde kullanmali")
    if not re.search(r"\bLIMIT\s+\$limit\s*$", kod, re.IGNORECASE):
        raise ValueError("Cypher LIMIT $limit ile bitmeli")
    for alan in _GEREKLI_ALANLAR:
        if not re.search(rf"\bAS\s+{alan}\b", kod, re.IGNORECASE):
            raise ValueError(f"Cypher gerekli sonuc alanini dondurmuyor: {alan}")


class TextToCypherUretici:
    """Ollama kullanarak soruya ozel graf traversal sorgusu uretir."""

    def __init__(
        self,
        url: str = config.OLLAMA_URL,
        model: str = config.TEXT_TO_CYPHER_MODEL,
    ) -> None:
        self.url = url.rstrip("/")
        self.model = model

    def prompt_kur(self, soru: str, madde_nolari: list[str]) -> str:
        return (
            f"{_SISTEM_TALIMATI}\n\n"
            f"BASLANGIC MADDELERI: {json.dumps(madde_nolari, ensure_ascii=False)}\n"
            f"SORU: {soru}\n\nCYPHER:"
        )

    def uret(self, soru: str, madde_nolari: list[str]) -> str:
        return self._prompttan_uret(self.prompt_kur(soru, madde_nolari), madde_nolari)

    def duzelt(
        self,
        soru: str,
        madde_nolari: list[str],
        onceki_cypher: str,
        neo4j_hatasi: str,
    ) -> str:
        """Neo4j'in reddettigi sorguyu hata mesaji ile yeniden urettirir."""
        prompt = (
            f"{self.prompt_kur(soru, madde_nolari)}\n\n"
            f"ONCEKI CYPHER:\n{onceki_cypher}\n\n"
            f"NEO4J HATASI:\n{neo4j_hatasi}\n\n"
            "Hatayi gider ve yalnizca duzeltilmis Cypher sorgusunu dondur."
        )
        return self._prompttan_uret(prompt, madde_nolari)

    def _prompttan_uret(self, prompt: str, madde_nolari: list[str]) -> str:
        son_hata: ValueError | None = None

        # Kucuk modeller bazen markdown, literal deger veya eksik alias uretebilir.
        # Ilk sorgu sozlesmeye uymazsa hatayi modele ver; ayni duzeltme promptuyla
        # en fazla iki ek deneme yap.
        for deneme in range(3):
            try:
                yanit = httpx.post(
                    f"{self.url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "think": False,
                        "options": {"temperature": 0.0},
                    },
                    timeout=config.TEXT_TO_CYPHER_TIMEOUT,
                )
                yanit.raise_for_status()
                cypher = cypher_yol_ifadesini_duzelt(
                    cypher_parametrelerini_duzelt(
                        cypher_temizle(yanit.json()["response"]), madde_nolari
                    )
                )
            except httpx.HTTPError as hata:
                raise RuntimeError(
                    f"Text-to-Cypher modeli erisilemez ({self.url}, {self.model}): {hata}"
                ) from hata
            except (ValueError, KeyError, TypeError) as hata:
                raise RuntimeError(
                    f"Text-to-Cypher modeli gecersiz yanit verdi: {hata}"
                ) from hata

            try:
                cypher_dogrula(cypher)
                return cypher
            except ValueError as hata:
                son_hata = hata
                prompt += (
                    f"\n\nONCEKI SORGU GECERSIZDI:\n{cypher}\n"
                    f"DOGRULAMA HATASI: {hata}\n"
                    "Yalnizca duzeltilmis Cypher sorgusunu dondur."
                )

        raise RuntimeError(
            f"Uretilen Cypher guvenlik kontrolunden gecemedi: {son_hata}"
        )
