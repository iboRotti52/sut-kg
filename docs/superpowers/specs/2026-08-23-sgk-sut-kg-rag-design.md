# SGK SUT — Knowledge Graph & RAG Case Study — Tasarım

Tarih: 2026-08-23

## 1. Amaç ve kapsam

SGK Sağlık Uygulama Tebliği (SUT) metnini iki bağımsız yolla sorgulanabilir hâle getirmek ve
ikisini aynı sorular üzerinde karşılaştırmak:

- **Pipeline A (Düz RAG):** metni yapıdan bağımsız chunk'lara bölüp Chroma'da arar.
- **Pipeline B (GraphRAG):** metni madde hiyerarşisine göre ayrıştırıp Neo4j'de graf olarak
  tutar, chunk'ları maddelere bağlar, aramayı Neo4j vector index'i üzerinden yapar ve
  bulduğu chunk'ın bağlamını graf üzerinden genişletir.

**Kaynak veri:** `sgk.pdf` — SUT'un tamamı, 257 sayfa, ~1.037.000 karakter. Case study
"küçük bir bölüm" öngörüyordu; elimizdeki dosya tam metin olduğu için tamamı işlenecek,
demo ve örnek sorular 4.2.x gibi somut bölümlere odaklanacak.

**Case study görevleriyle eşleşme:**

| Görev | Karşılığı |
|---|---|
| 1 — Madde sınırlarından chunk'lama | `parse.py` + `chunking.py` |
| 2 — Neo4j'de `madde_no` + `ham_metin` node'ları, `ALT_MADDESI` ilişkisi | `stores/neo4j_store.py` |
| 3 — Embedding + benzerlik araması + cevap üretimi | `embedding.py`, iki pipeline, `generation.py` |

Görev 2'nin şartı aynen karşılanıyor; `Chunk` node'ları ve hibrit bağlam genişletme bunun
üzerine eklenen kısımdır.

## 2. Ayrıştırma yaklaşımı

### 2.1 Problem

SUT'ta madde numaraları makine-okunur ama düz regex yeterli değil. Metin üzerinde yapılan
prototipte katı regex 482, gevşek regex 538 başlık yakaladı; aradaki fark iki hata sınıfından
oluşuyor.

**Yanlış pozitifler (gevşek regex'in yakalayıp yakalamaması gerekenler):**

- Liste maddeleri: `1- Gleason skorunun 8 veya üzerinde olması`
- Binlik ayraçlı sayılar: `3.500 (üçbinbeşyüz) TL+KDV, yurt dışı uçuşlar için...`
- Cümle içi çapraz referanslar: `1.8.3 maddelerinde tanımlanan katılım payları alınmaz.`
- `2.2.2.A(5) fıkrası göz önünde bulundurularak...`

**Kaçanlar (katı regex'in yakalayamadığı gerçek başlıklar):**

- En-dash ayraç: `2.4.4.L – Epidural Girişimler (Ek:RG-25/3/2017-30018)(84)`
- Ayraçsız başlık: `3.3.11 Ayakta ağız ve diş tedavilerinde tıbbi malzeme temin/ödeme usulü`
- Türkçe harf bileşeni: `2.4.4.İ-1-3`, tire+harf bileşeni: `2.4.3-A - Sağlık Bakanlığı GBP`
- Belgenin kendi yazım hatası: `2.4.4.İ.1-4 - Kayıtların tutulması` (dizi `2.4.4.İ-1-1/-2/-3`
  diye gider; ayraç `.` olarak yanlış dizilmiş)
- `3.3.4 – Greftler`, `3.3.33.D – Beyin sapı implantı`, `2.4.4.Ö – İntraoperatif Nöronavigasyon`

### 2.2 Çözüm: aday tespiti + sıra doğrulaması

Seçilen yaklaşım iki aşamalı:

1. **Aday tespiti.** Satır başına çapalı regex tüm numara benzeri dizileri toplar.
   Ayraç olarak `-`, `–`, `—` ve ayraçsız durum kabul edilir. Numara dilbilgisi bileşen
   tabanlıdır: `\d{1,2}(?:[.\-](?:\d{1,3}|[A-ZÇĞİÖŞÜ]))*+` — böylece hem `4.2.6.A-1` hem
   `2.4.3-A` hem `2.4.4.İ-1-3` yakalanır. Possessive quantifier (`*+`) şarttır: geri izleme
   açık kalırsa `1.8.1, 1.8.2 ve ...` satırında numara `1.8`'e kısalıp yanlış eşleşir.
   Girinti toleransı `\s{0,4}` olmalıdır — gerçek metinde `   3.3.27 - Kanama durdurmada
   kullanılan tıbbi malzemeler` üç boşluk girintilidir.
2. **Sıra doğrulaması.** Her aday, belge içindeki mevcut konuma göre kabul veya reddedilir.
   - **Referans kümesi:** mevcut madde ve tüm ataları.
   - **Aday kümesi:** adayın kendisi ve tüm ataları. Bu şart bölüm geçişleri için zorunludur:
     `1.11` → `2.1` geçişinde `2` hiçbir zaman başlık olarak yazılmaz (bölüm başlıkları
     "İKİNCİ BÖLÜM" diye metindir), ancak `2.1`'in atası `2`, `1`'in ardılıdır. Bu kural
     olmadan ayrıştırıcı ikinci bölümde kopar ve bir daha toparlanamaz.
   - **Çocuk:** `ust_madde_no(aday) == referans` ve adayın son bileşeni makul bir ilk çocuk
     (rakamsa tek haneli ve ≤ 2, harfse alfabede ilk iki harften biri). Tek hane şartı
     zorunludur: `int("000") == 0 ≤ 2` olduğundan sıfır dolgulu binlik grubu aksi halde
     makul sayılır ve `2.000` atası `2` üzerinden kabul edilir.
   - **Ardıl:** aynı üst madde ve son bileşenler arası mesafe 1–3. Bu tolerans mülga
     maddelerin atlanmasına izin verirken `3.500`'ü (mesafe 498) eler.
   - **Zincir kontrolü:** kabul bir ata üzerinden geldiyse, o atadan adaya inen her adım
     makul bir ilk çocuk olmalıdır. Bu, aday kümesi kuralının `3.500`'ü geri sokmasını
     engeller (`3` geçerli bir ardıldır ama `3` → `3.500` adımı makul değildir).
3. **Ayraç düzeltmesi.** Sıra doğrulaması başarısızsa numaradaki `.`/`-` ayraçlarının tüm
   kombinasyonları denenir; geçerli olanlar arasından **en az ayraç değişikliği** gerektiren
   seçilir ve bu asgari seviyede tek aday varsa kabul edilir. Bu, resmî belgedeki
   `2.4.4.İ.1-4` yazım hatasını yakalar: dizi `2.4.4.İ-1-1/-2/-3` diye gider, `.` ile
   kırılmıştır. İki varyant geçerlidir (`2.4.4.İ-1.4` ve `2.4.4.İ-1-4`); en-az-değişiklik
   kuralı doğru olanı seçer.
4. **Tekrar kuralı.** Aynı `madde_no` iki kez kabul edilirse: iki başlık 3 satırdan yakınsa
   öncekinin gövdesiz eski bir başlık olduğu kabul edilir ve sonraki onun yerini alır
   (gerçek vaka: `5.3.1` — ilki `(Değişik:RG-...)` etiketli gövdesiz başlık). Daha uzaksa
   sonraki reddedilir (gerçek vaka: `6.3.3` içinde geçici hüküm olarak tekrarlanan `4.4.1`).

Ek eleme kuralları (sıra doğrulamasından önce, ucuz):

- Seviye en az 2 olmalı — tek başına `1-`, `2-` liste maddelerini eler.
- Başlık `(5)` gibi bir fıkra numarasıyla başlıyorsa reddedilir (`2.2.2.A(5) fıkrası` vakası).
- Başlık küçük harfle başlıyorsa reddedilir (`1.8.3 maddelerinde tanımlanan` vakası).
- Başlık harf/rakam/`(` dışında bir şeyle başlıyorsa reddedilir (`1.8.1, 1.8.2 ve ...` vakası).

**Girinti bir ayırt edici değildir.** Kabul edilen 499 başlığın 498'i sütun 0'dadır, ancak
yanlış pozitiflerin de tamamı sütun 0'dadır — pypdf düzen boşluklarını kırpar. Eleme işini
sıra doğrulaması yapar.

### 2.3 Doğrulanmış sonuçlar

Bu algoritma tam metin üzerinde çalıştırıldı: **499 madde kabul, `madde_no` çakışması yok,
1 otomatik yazım hatası düzeltmesi** (`2.4.4.İ.1-4` → `2.4.4.İ-1-4`), **3 sıra-dışı red** —
`3.500 (üçbinbeşyüz) TL`, `2.000 IU HBIg`, ve `6.3.3` içindeki geçici hüküm tekrarı `4.4.1`.
Üçü de doğru redlerdir. Seviye dağılımı: 2→37, 3→186, 4→157, 5→104, 6→12, 7→3.

**Reddedilen adaylar sessizce atılmaz**; `data/reports/reddedilen_adaylar.tsv` dosyasına
satır numarası, aday numara, red gerekçesi ve satır metni ile yazılır. Parser'ın nerede
karar verdiği bu dosyadan denetlenebilir.

### 2.4 Değerlendirilip elenen alternatifler

- **PDF layout sinyalleri (punto/kalınlık, PyMuPDF):** SUT'ta başlıklar gövdeyle aynı puntoda
  ve `(Değişik:RG-...)` etiketleri satır içinde geçiyor; sinyal zayıf, ekstra bağımlılığın
  karşılığı yok.
- **LLM ile yapılandırma:** 257 sayfa için pahalı ve tekrarlanamaz; numaralandırma zaten
  makine-okunur olduğu için gereksiz.

## 3. Veri modeli

### 3.1 Madde

`parse.py` çıktısı, `data/interim/maddeler.jsonl`:

| Alan | Açıklama |
|---|---|
| `madde_no` | `"4.2.6.A-1"` |
| `baslik` | Başlık satırının numaradan sonraki kısmı |
| `ham_metin` | Bir sonraki kabul edilmiş başlığa kadarki tüm metin |
| `ust_madde_no` | Numaradan türetilir, tahmin edilmez |
| `seviye` | Numaranın bileşen sayısı |
| `sayfa` | Başlığın geçtiği PDF sayfası |

`ust_madde_no` türetme kuralı tamamen sözlükseldir; son bileşen atılır:
`4.2.6.A-1` → `4.2.6.A` → `4.2.6` → `4.2` → `4` → `None`.

### 3.2 Pipeline A — Chroma

Yapı bilgisi hiç kullanılmaz. `extract.py` çıktısı olan düz metin, ~800 karakterlik,
~100 karakter overlap'li, cümle sınırına yaslanan parçalara bölünür. Metadata olarak yalnızca
parçanın sıra numarası taşınır — madde numarası, başlık, hiyerarşi **yoktur**.
Bu kasıtlıdır: karşılaştırmanın kontrol grubu naive RAG'in dürüst hâli olmalıdır.

Chroma gömülü modda çalışır, `data/chroma/` altına kalıcı yazar. Ölçülen chunk sayısı ~1480.
Koleksiyon adı `sut_duz`; kosinüs uzayı `configuration={"hnsw": {"space": "cosine"}}` ile kurulur
ve `query()` **mesafe** döndüğü için benzerlik `1 - mesafe` olarak hesaplanır.

### 3.3 Pipeline B — Neo4j

```cypher
(:Madde {madde_no, baslik, ham_metin, seviye, sayfa})
(alt:Madde)-[:ALT_MADDESI]->(ust:Madde)
(:Chunk {chunk_id, sira, metin, embedding})-[:PARCASI]->(:Madde)
```

`ALT_MADDESI` yönü Türkçe okunuşuyla aynıdır: `(4.2.6.A-1)-[:ALT_MADDESI]->(4.2.6.A)`,
yani "şu, bunun alt maddesidir".

Kısıtlar ve indeksler:

- `CREATE CONSTRAINT madde_no_unique FOR (m:Madde) REQUIRE m.madde_no IS UNIQUE`
- `CREATE CONSTRAINT chunk_id_unique FOR (c:Chunk) REQUIRE c.chunk_id IS UNIQUE`
- `CREATE VECTOR INDEX chunk_embedding FOR (c:Chunk) ON c.embedding` — 768 boyut, kosinüs.

Chunk'lar **madde sınırları içinde** üretilir. Madde metni 1200 karakterden uzunsa fıkra
sınırlarından — `(1)`, `(2)`, ... — bölünür; her parçanın başına madde başlığı eklenir ki
parça tek başına da bağlamını taşısın. Fıkra bölmesi de yetmezse 2400 karakterlik sert bir
tavan uygulanır: `4.2.14.C` ("Özel düzenleme yapılan ilaçlar") tek başına 161.000 karakterdir
ve numaralı alt maddesi yoktur, yalnızca fıkra ve bent taşır. Ölçülen chunk sayısı ~1920.

`Madde.ham_metin` zaten yalnızca maddenin **kendi** metnidir — ayrıştırıcı gövdeyi bir sonraki
başlığa kadar (seviye farkı gözetmeden) aldığı için alt maddelerin metni içeride tekrar etmez.
§4'teki "ata maddenin kendi doğrudan metni" şartı bu sayede ek iş gerektirmez.

Pipeline B'nin dışarıda ayrı bir vektör store'a ihtiyacı yoktur; arama da bağlam genişletme
de graf içinde gerçekleşir.

## 4. Arama ve bağlam

Her iki pipeline aynı arayüzü uygular: `retrieve(soru: str, k: int) -> list[RetrievedChunk]`.

**Pipeline A:** soruyu embedding'e çevir → Chroma'da top-k kosinüs → parçaları skorlarıyla döndür.

**Pipeline B:** soruyu embedding'e çevir → Neo4j vector index ile top-k `Chunk` →
her chunk'tan `PARCASI` ile `Madde`'ye çık → bağlamı genişlet → tekilleştir → madde
numarasına göre sırala → birleştirilmiş bağlamı döndür.

Genişletme kuralı kesindir:

- **Atalar:** `ALT_MADDESI` zinciriyle en fazla 2 seviye yukarı. Ata maddelerin `ham_metin`'i
  değil, yalnızca kendi doğrudan metni alınır (alt maddelerinin metni tekrar edilmez).
- **Kardeşler:** yalnızca bulunan maddenin doğrudan kardeşleri, yalnızca `baslik` düzeyinde
  (tam metin değil). Amaç modele "yanında başka hangi maddeler var" bilgisini vermek,
  bağlamı şişirmek değil.

Toplam bağlam bir karakter tavanıyla sınırlanır; tavan aşılırsa önce kardeş başlıkları,
sonra en uzak atalar kırpılır — bulunan chunk'ın kendisi asla kırpılmaz.

**Beklenen fark, somut örnek.** "Büyüme hormonu tedavisi için rapor kim tarafından
düzenlenmeli?" sorusunda:

- Pipeline A, `4.2.6.A-1`'in ortasından kesilmiş bir parça getirir ve hangi maddeden
  geldiğini söyleyemez.
- Pipeline B, `4.2.6.A-1`'i bulur ve üst maddesi `4.2.6.A`'yı da bağlama ekler. "Rapor en
  fazla 1 yıl süreyle geçerlidir, hastanın yaşı ve fiziki boy uzunluğu bu rapora
  yazılacaktır" kuralı orada yazar ve Pipeline A onu göremez.

Ayrıca Pipeline B doğrudan graf gezinmeye de izin verir — `madde_no` ile tam madde ve alt
ağacını Cypher'la çekmek (soru değil, adres alan erişim).

### 4.1 Embedding

`intfloat/multilingual-e5-base`, 768 boyut. Türkçe'de kayda değer performans, ~1.1 GB.
Modelin gerektirdiği `query:` / `passage:` önekleri uygulanır — sorgu ve doküman farklı
önek alır. CPU'da tek seferlik indeksleme birkaç dakika sürer.

## 5. Üretim katmanı

Retrieval'dan tamamen ayrıdır. Ortak protokol:

```python
class Generator(Protocol):
    def generate(self, soru: str, chunks: list[RetrievedChunk]) -> str: ...
```

- **`ExtractiveGenerator`** — hiçbir dış bağımlılığı yoktur. Getirilen parçaları
  `madde_no`, benzerlik skoru ve metinle listeler. Case study bunu yeterli sayıyor.
- **`OllamaGenerator`** — aynı bağlamı `http://localhost:11434` üzerindeki lokal modele
  prompt olarak verir. Prompt Türkçe cevap ister ve yalnızca verilen bağlama dayanmasını,
  bağlamda yoksa "belirtilmemiş" demesini şart koşar.

Her iki pipeline aynı generator'ı kullanır; cevap kalitesindeki fark yalnızca bağlamdan
gelir. Karşılaştırmanın adil olması buna bağlıdır.

Ollama çalışmıyorsa net bir uyarı verilip `ExtractiveGenerator`'a düşülür; demo kırılmaz.

## 6. Proje yapısı

```
graph rag2/
  pyproject.toml
  .env.example              # NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, OLLAMA_MODEL
  docker-compose.yml        # neo4j:5.26
  data/
    raw/sgk.pdf
    interim/sut.txt, maddeler.jsonl
    reports/reddedilen_adaylar.tsv
    chroma/
  sut_kg/
    config.py               # .env, model adları, eşikler
    modeller.py             # Madde/Chunk/Baglam, Pipeline & Uretici protokolleri
    extract.py              # PDF → metin + satır→sayfa haritası
    numara.py               # madde numarası dilbilgisi ve sıra doğrulaması
    parse.py                # metin → Madde[] (aday tespiti + sıra doğrulaması)
    chunking.py             # duz_chunkla() | madde_chunkla()
    embedding.py            # e5 sarmalayıcı, query:/passage: önekleri
    stores/chroma_store.py
    stores/neo4j_store.py
    pipelines/duz_rag.py
    pipelines/graph_rag.py
    pipelines/fabrika.py    # CLI ve Streamlit'in paylaştığı pipeline kurulumu
    generation.py
    cli.py
  app.py                    # Streamlit
  tests/
```

Her modülün tek bir işi vardır. İki pipeline `embedding.py` ve `generation.py`'ı paylaşır,
birbirini tanımaz — biri kaldırıldığında diğeri çalışmaya devam eder.

## 7. Komutlar

```bash
sut parse           # → sut.txt, maddeler.jsonl, reddedilen_adaylar.tsv + istatistik özeti
sut build-flat      # → Chroma index
sut build-graph     # → Neo4j: Madde + Chunk, ALT_MADDESI, vector index
sut ask "soru" --mode flat|graph --generator extractive|ollama
sut compare "soru"  # iki pipeline yan yana
```

`sut parse` çıktısında özet istatistik yazdırılır: kabul edilen madde sayısı, seviye
dağılımı, reddedilen aday sayısı ve red gerekçelerinin dağılımı.

## 8. Streamlit arayüzü

`app.py` CLI ile aynı çekirdeği kullanır, kendi mantığını içermez. Soru kutusu, generator
seçici, iki kolonlu yan yana görünüm:

- **Sol kolon (Düz RAG):** getirilen ham parçalar, benzerlik skorları, üretilen cevap.
- **Sağ kolon (GraphRAG):** bulunan chunk, ait olduğu madde, eklenen ata zinciri
  (`4.2.6.A-1 ← 4.2.6.A ← 4.2.6`) rozet olarak, üretilen cevap.

Fark ekranda doğrudan görünür.

## 9. Test stratejisi

pytest. Ağırlık en kırılgan parça olan ayrıştırıcıda:

- **Sıra doğrulayıcı birim testleri**, metinden çıkarılmış gerçek vakalarla.
  Reddedilmeli: `3.500 (üçbinbeşyüz) TL`, `1.8.3 maddelerinde tanımlanan`,
  `1- Gleason skorunun`, `2.2.2.A(5) fıkrası`.
  Kabul edilmeli: `2.4.4.L – Epidural Girişimler`, `3.3.11 Ayakta ağız ve diş tedavilerinde`,
  `3.3.4 – Greftler`, `2.4.3-A - Sağlık Bakanlığı GBP`, `   3.3.27 - Kanama durdurmada` (girintili).
  Düzeltilerek kabul edilmeli: `2.4.4.İ.1-4` → `2.4.4.İ-1-4`.
- **`ust_madde_no` türetme** tablo testi.
- **4.2.6 golden fixture:** bu bölümün ayrıştırılması tam olarak şu 11 numarayı vermeli —
  `4.2.6`, `4.2.6.A`, `4.2.6.A-1` … `4.2.6.A-5`, `4.2.6.B`, `4.2.6.B-1` … `4.2.6.B-3`.
- **Chunking:** chunk madde sınırını aşmaz, her parçaya başlık eklenir, uzun madde bölünür.
- **Store testleri** `@pytest.mark.neo4j` ile işaretlenir; instance yoksa skip edilir.
- **Uçtan uca smoke:** küçük bir fixture metniyle her iki pipeline sorguyu tamamlar.

## 10. Hata yönetimi

- Neo4j'e bağlanılamıyorsa graph komutları `docker compose up -d` önerisiyle durur.
- Ollama yanıt vermiyorsa uyarı verilip `ExtractiveGenerator`'a düşülür.
- Embedding modeli lokalde yoksa ilk çalıştırmada indirileceği açıkça bildirilir.
- `sut ask --mode graph` çağrılırken graf boşsa `sut build-graph` çalıştırılması istenir.

## 11. Kapsam dışı (YAGNI)

- Vektör veritabanı olarak Qdrant/FAISS; Chroma gömülü mod yeterli.
- Reranker, sorgu genişletme, HyDE.
- İlaç adı / hekim branşı gibi varlıkların ayrı node olarak çıkarılması — case study
  madde hiyerarşisini istiyor, varlık grafını değil.
- Kimlik doğrulama, çok kullanıcılı kullanım, deployment.
- `(Değişik:RG-...)` mevzuat değişiklik etiketlerinin yapılandırılıp zaman boyutu kurulması.
