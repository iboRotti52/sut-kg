# SUT KG & RAG

SGK Sağlık Uygulama Tebliği'ni (SUT) iki bağımsız retrieval pipeline'ıyla
karşılaştıran bir case study:

- **Düz RAG:** Yapıyı bilmeyen parçalama + Chroma vektör araması.
- **GraphRAG:** Madde kimliğini ve hiyerarşiyi koruyan parçalama + Neo4j vektör
  araması + soruya özel **Text-to-Cypher** graf genişletmesi.

GraphRAG artık sabit “iki ata getir” gibi bir traversal kullanmaz. Önce vektör
aramasıyla çekirdek maddeleri bulur; yerel model soruya ve bu çekirdeklere bakarak üst,
alt veya kardeş maddelere giden salt-okunur Cypher sorgusunu üretir.

## Mimari

```text
SUT PDF
  │
  └─ sut parse ──► maddeler.jsonl (499 madde)
          │
          ├─ sut build-flat ──► Chroma (1771 düz chunk)
          │                         │
          │                         └─ soru ─► top-k düz parça
          │
          └─ sut build-graph ─► Neo4j
                                499 Madde / 1735 Chunk / 459 ALT_MADDESI
                                      │
                                      ├─ soru embedding'i ─► top-k çekirdek
                                      ├─ soru + çekirdek ─► Ollama Text-to-Cypher
                                      ├─ güvenlik doğrulaması + okuma zaman aşımı
                                      └─ Neo4j graf yolu ─► genişletilmiş bağlam

                     CLI veya Streamlit: sonuçları yan yana gösterir
```

Önemli ayrım: **Text-to-Cypher modeli cevap üretmez; graf üzerinde hangi yolun
izleneceğini seçer.** Son yanıt üreticisi ayrıca `extractive` veya `ollama` olabilir.
Bu nedenle “yanıt üretici: extractive + Text-to-Cypher: açık” geçerli ve önerilen bir
inceleme biçimidir.

| Görev | Temel modüller |
|---|---|
| PDF ayrıştırma ve hiyerarşi | `extract.py`, `parse.py`, `numara.py` |
| Düz RAG | `pipelines/duz_rag.py`, `stores/chroma_store.py` |
| GraphRAG | `pipelines/graph_rag.py`, `stores/neo4j_store.py` |
| Text-to-Cypher | `text_to_cypher.py` |
| CLI ve arayüz | `cli.py`, `app.py` |

## Kurulum

Python 3.12, Docker/Neo4j ve Text-to-Cypher kullanılacaksa Ollama gerekir.

```bash
uv venv -p 3.12
uv pip install -e ".[dev]"
cp .env.example .env
```

### Kaynak PDF

Repo SUT PDF'ini içermez. SGK'nın yayımladığı PDF'i şu konuma koyun:

```bash
cp /indirdiginiz/yer/sut.pdf data/raw/sgk.pdf
```

Bu repodaki sayılar 257 sayfalık kaynak sürümle ölçülmüştür. Başka bir sürümde madde
ve chunk sayıları değişebilir.

### Neo4j

`.env` içindeki `NEO4J_PASSWORD`, `docker-compose.yml` ile eşleşmelidir. Varsayılan
şifre `sutsutsut` değeridir.

```bash
docker compose up -d
```

Neo4j Browser: http://localhost:7474

### Ollama ve model rolleri

```bash
ollama pull qwen3:8b
```

Varsayılanlar:

```dotenv
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:8b
TEXT_TO_CYPHER_MODEL=qwen3:8b
```

İki Ollama kullanımı birbirinden bağımsızdır:

- `--generator extractive`: Sonucu yalnızca getirilen RAG parçalarıyla gösterir.
- `--graph-genislet`: Ollama'yı yalnızca Cypher üretmek için çağırır.
- `--generator ollama`: Son doğal dil cevabını da Ollama'ya ürettirir.

Ollama'ya hiç istek göndermeden yalnızca retrieval sonuçlarını görmek için
`extractive` kullanın ve Text-to-Cypher genişletmesini kapatın.

## Veriyi hazırlama ve çalıştırma

```bash
uv run sut parse
uv run sut build-flat
uv run sut build-graph

# Yalnız Neo4j vektör çekirdeği; Ollama çağrılmaz
uv run sut ask "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?" \
  --mod graph --generator extractive

# Extractive sonuç + soruya özel Text-to-Cypher graf genişletmesi
uv run sut ask "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?" \
  --mod graph --generator extractive --graph-genislet

# İki pipeline'ı karşılaştır
uv run sut compare "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?" \
  --generator extractive --graph-genislet

streamlit run app.py
```

Streamlit arayüzü http://localhost:8501 adresinde açılır. Arayüzde Text-to-Cypher
anahtarı varsayılan olarak açıktır; yanıt üretici varsayılanı `extractive`tir. Sağ
kolonda çekirdek maddeler, üretilen Cypher ve grafın eklediği maddeler ayrı gösterilir.

CLI seçenekleri:

- `--mod duz|graph`: Tek pipeline seçer.
- `--generator extractive|ollama`: Son yanıt biçimini seçer.
- `--graph-genislet`: GraphRAG'de Text-to-Cypher'ı açar.
- `--k N`: Vektör aramasından alınan parça sayısını belirler; varsayılan 5.

## Text-to-Cypher akışı ve güvenlik

1. Neo4j vektör indeksi soruyla en benzer `Chunk` düğümlerini bulur.
2. Bu chunk'ların `madde_no` değerleri `$madde_nolari` parametresine dönüşür.
3. Ollama, soruya göre üst/alt/kardeş yolunu seçen Cypher üretir.
4. Sorgu çalıştırılmadan önce dar bir sözleşmeyle doğrulanır:
   - yalnızca `MATCH` tabanlı salt-okunur sorgu,
   - çekirdek zorunlu olarak `$madde_nolari` parametresine bağlı,
   - sınırsız ve `*0..` yollar yasak,
   - sonuç alanları ve `LIMIT $limit` zorunlu,
   - yazma, prosedür, APOC, alt sorgu ve SQL anahtar kelimeleri yasak.
5. Model çekirdekleri literal liste halinde yazarsa, yalnızca liste parametreyle birebir
   aynıysa güvenli biçimde `$madde_nolari`na çevrilir.
6. Neo4j sözdizimi hatası verirse hata modele iletilir ve en fazla iki düzeltme denenir.
7. Sorgu read routing ve 10 saniyelik veritabanı zaman aşımıyla çalıştırılır.
8. Çekirdek metin daima korunur; graf sonucu `BAGLAM_TAVANI` içine sığdığı ölçüde eklenir.

Örnek olarak model şu tipte bir alt-madde traversal'ı üretebilir:

```cypher
MATCH (cekirdek:Madde)
WHERE cekirdek.madde_no IN $madde_nolari
MATCH (m:Madde)-[:ALT_MADDESI*1..3]->(cekirdek)
RETURN DISTINCT m.madde_no AS madde_no, m.baslik AS baslik,
       m.ham_metin AS ham_metin, m.ust_madde_no AS ust_madde_no,
       m.seviye AS seviye, m.sayfa AS sayfa
ORDER BY m.seviye DESC, m.madde_no
LIMIT $limit
```

## Graf şeması

```text
(:Chunk)-[:PARCASI]->(:Madde)
                           │
                           └─[:ALT_MADDESI]─► (:Madde)
                              çocuk              ebeveyn
```

- `Madde`: 499 düğüm; `madde_no` benzersizdir.
- `Chunk`: 1735 düğüm; her chunk yapısal `madde_no` kimliğini korur.
- `ALT_MADDESI`: 459 ilişki; yön **çocuktan ebeveyne** doğrudur.
- `chunk_embedding`: Neo4j native cosine vektör indeksi.

40 maddenin üst düğümü yoktur; bunlar belgede numaralı düğüm olarak bulunmayan bölüm
köklerine bağlanır. EK-2/B ve EK-2/C gibi ayrı ek belgeler bu grafın parçası değildir.

## Güncel karşılaştırma

9 Eylül 2026 koşusu; `k=5`, `qwen3:8b`, son yanıt `extractive`. Böylece doğal dil
üretimi değil retrieval ve graf genişletmesi ölçülmüştür. Süreler yerel tek koşudur;
benchmark değildir.

| Soru | Düz bağlam | Graf çekirdeği | T2C sonrası | Eklenen maddeler | T2C süresi |
|---|---:|---:|---:|---|---:|
| Ev hemodiyalizi koşulları | 3505 | 1300 | 1300 | — | 8.45 sn |
| Büyüme hormonu raporu | 3516 | 2499 | 4852 | `4.2.6.A-3`, `4.2.6.A-4` | 7.64 sn |
| Laron/mecasermin sonlandırma | 3191 | 8741 | 8741 | — | 8.55 sn |
| IVF kayıt sorumluluğu | 3363 | 2249 | 5519 | `2.4.4.İ-1-1`, `2.4.4.İ-1-3` | 10.01 sn |
| Diyaliz yetkili sunucuları | 3310 | 3595 | 5656 | `2.2.1`, `2.2.2`, `2.2.1.A`, `2.2.1.B` | 10.97 sn |
| Epidural maddenin yeri | 3300 | 3218 | 3218 | — | 17.35 sn |

Altı sorunun üçünde graf yeni madde ekledi; ikisinde üretilen yol geçerli olsa da
çekirdeklerin o yönde komşusu olmadığı için bağlam değişmedi, birinde ise çekirdek
bağlam zaten tavanı aşmıştı. Bu, Text-to-Cypher'ın her soruda otomatik kazanç
sağlamadığını gösterir.

### Ne iyileşti?

- Sabit ata derinliği kaldırıldı; yol soruya göre üretiliyor.
- GraphRAG'in en güçlü, deterministik avantajı madde kimliğidir. Örneğin düz sonuç
  `duz-848` derken GraphRAG `4.2.6.A#0` döndürür.
- Büyüme hormonu, IVF ve diyaliz örneklerinde çekirdekte olmayan ilişkili maddeler
  bağlama gerçekten eklendi.
- Cypher ve eklenen madde listesi arayüzde görünür; davranış denetlenebilir.

### Ne kanıtlanmadı?

- Bu altı soru istatistiksel bir değerlendirme değildir.
- Extractive üretici genişletilmiş `baglam.metin` üzerinden yeni bir cevap sentezlemez;
  bu koşu cevap doğruluğunu değil retrieval davranışını ölçer.
- Her eklenen madde yararlı değildir. Örneğin “diyaliz yetkili sunucuları” sorusunda
  model hiyerarşik olarak ilişkili `2.2.*` maddelerini de ekledi; bunların cevapla
  ilgisi ayrıca insan veya answer-level değerlendirmeyle ölçülmelidir.
- Text-to-Cypher, vektör aramasının kaçırdığı tamamen bağlantısız doğru maddeyi bulamaz;
  traversal çekirdek düğümlerden başlamak zorundadır.

Tam top-k kimlikleri, kullanılan Cypher'lar ve soru bazlı yorumlar için
[`docs/karsilastirma-ornekleri.md`](docs/karsilastirma-ornekleri.md) dosyasına bakın.

## Bilinen sınırlar

- Graf yalnız madde hiyerarşisini modeller. Kurum, uzmanlık, koşul, ilaç ve tarih gibi
  kavramlar ayrı düğüm/ilişki değildir; Text-to-Cypher yalnız mevcut şema üzerinde
  dolaşabilir.
- `4.2.14.C` yaklaşık 161 bin karakterlik çok büyük bir maddedir ve 77 chunk üretir.
  Laron sorusunda top-k'nın üç sırasını doldurup çekirdek bağlamını 8741 karaktere
  çıkarmıştır. Mevcut tavan yalnız eklenen graf maddelerine uygulanır; çekirdeği
  kırpmaz. Bu düzeltilmesi gereken ayrı bir retrieval/bütçe problemidir.
- Küçük yerel modelin Cypher üretimi gecikme ve değişkenlik ekler. Doğrulama güvenliği
  artırır ama semantik olarak alakasız, yine de geçerli bir graf yolunu engellemez.
- Mevzuat değişiklik etiketleri düz metindir; yürürlük tarihi ayrı bir zaman grafı
  olarak modellenmez.
- Düz RAG'in madde-körlüğü bilinçli kontrol tasarımıdır. Bazı düz chunk'lar başlık
  satırını metin içinde taşısa da kimlik yapısal metadata değildir.
- Kaynak sürüm güncellendiğinde PDF yeniden ayrıştırılmalı ve iki depo yeniden
  oluşturulmalıdır.

## Ayrıştırma özeti

257 sayfalık kaynakta 499 benzersiz madde kabul edilmiştir. Seviye dağılımı:

| Seviye | Madde sayısı |
|---|---:|
| 2 | 37 |
| 3 | 186 |
| 4 | 157 |
| 5 | 104 |
| 6 | 12 |
| 7 | 3 |

Belgedeki `2.4.4.İ.1-4` yazım hatası, komşu madde dizisiyle tutarlı olacak şekilde
`2.4.4.İ-1-4` olarak düzeltilir ve raporlanır. Reddedilen adaylar ile düzeltmeler
`data/reports/` altında tutulur.

## Testler

```bash
# Günlük, graf verisini silmeyen testler
uv run pytest -m "not yavas and not neo4j"

# Tam paket; Neo4j testleri grafı sıfırlayabilir
uv run pytest -v
uv run sut build-graph
```

Text-to-Cypher testleri; salt-okunur doğrulama, parametre normalizasyonu, yol biçimi
normalizasyonu ve Neo4j sözdizimi düzeltme denemelerini kapsar.
