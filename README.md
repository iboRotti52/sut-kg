# SUT KG & RAG

SGK Sağlık Uygulama Tebliği (SUT) metnini, iki bağımsız retrieval-augmented generation
(RAG) pipeline'ıyla sorgulanabilir hale getiren bir case study. Aynı soru, aynı embedding
modeli, aynı üretim katmanı ile hem yapıyı bilmeyen düz bir RAG'a (Pipeline A, Chroma)
hem de tebliğin madde hiyerarşisini bir bilgi grafına (knowledge graph) çeviren bir
GraphRAG'a (Pipeline B, Neo4j) sorulur; çıktılar yan yana karşılaştırılır.

## 1. Ne yapıyor

```
                     ┌──────────────┐
   SUT PDF  ───────▶ │  sut parse   │ ───▶ data/interim/maddeler.jsonl (499 madde)
                     └──────────────┘         + red/düzeltme raporları
                            │
              ┌─────────────┴─────────────┐
              ▼                           ▼
   ┌────────────────────┐      ┌────────────────────────┐
   │ sut build-flat      │      │ sut build-graph          │
   │ Pipeline A: düz RAG │      │ Pipeline B: GraphRAG      │
   │ Chroma (1871 chunk) │      │ Neo4j (499 Madde,         │
   │ madde bilgisi yok   │      │ 1735 Chunk, 459 ALT_MADDESI)│
   └──────────┬──────────┘      └──────────┬───────────────┘
              │                            │
              └─────────────┬──────────────┘
                             ▼
                    sut ask / sut compare
                    (aynı soru, yan yana)
                             │
                             ▼
                     streamlit run app.py
```

Case study'nin üç görevi şu modüllerde karşılanıyor:

| Görev | Modül(ler) |
|---|---|
| Belgeyi yapılandırılmış hale getirme (ayrıştırma, madde hiyerarşisi) | `sut_kg/extract.py`, `sut_kg/parse.py`, `sut_kg/numara.py` |
| İki bağımsız RAG pipeline'ı (düz vs. graf) | `sut_kg/chunking.py`, `sut_kg/pipelines/duz_rag.py`, `sut_kg/pipelines/graph_rag.py`, `sut_kg/stores/chroma_store.py`, `sut_kg/stores/neo4j_store.py` |
| Sorgulama arayüzü ve karşılaştırma (CLI + Streamlit) | `sut_kg/cli.py`, `app.py`, `sut_kg/generation.py` |

## 2. Kurulum

```bash
uv venv -p 3.12
uv pip install -e ".[dev]"
cp .env.example .env
```

`.env` içindeki `NEO4J_PASSWORD` docker-compose'daki ile eşleşmeli (varsayılan
`sutsutsut`). Docker Desktop'ı açıp Neo4j'i ayağa kaldırın:

```bash
docker compose up -d
```

Neo4j konsolu: http://localhost:7474 (kullanıcı `neo4j`, şifre `.env`'deki).

**Opsiyonel — Ollama (yerel LLM üretimi için):** `sut ask` / `sut compare` komutları
varsayılan olarak `extractive` üretici kullanır (LLM gerektirmez, getirilen parçaları
olduğu gibi listeler). `--generator ollama` ile gerçek bir LLM cevabı üretmek isterseniz
[Ollama](https://ollama.com)'yı kurup modeli çekin:

```bash
ollama pull qwen3:8b
```

`.env` içindeki `OLLAMA_URL` (varsayılan `http://localhost:11434`) ve `OLLAMA_MODEL`
(varsayılan `qwen3:8b`) bu kuruluma göre ayarlı. Ollama çalışmıyorsa `ollama` üretici
düşünülebilir bir hata mesajıyla erken çıkar; `extractive` her zaman çalışır.

## 3. Çalıştırma sırası

```bash
uv run sut parse         # PDF -> maddeler.jsonl + red/düzeltme raporları
uv run sut build-flat    # Pipeline A: duz chunk'lama -> Chroma
uv run sut build-graph   # Pipeline B: madde grafı + chunk'lar -> Neo4j (Docker calisiyor olmali)

uv run sut ask "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?" --mod graph
uv run sut compare "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?"

streamlit run app.py     # tarayıcıdan iki modu yan yana deneyin
```

`sut ask` tek pipeline (`--mod duz|graph`), `sut compare` her iki pipeline'ı aynı soru
için art arda çalıştırıp `Bulunan maddeler` / `Graftan eklenen atalar` bilgisini de
basar. İkisi de `--generator extractive|ollama` ve `--k <sayı>` (varsayılan 5) kabul
eder.

**İş akışı tuzağı:** `uv run pytest` tüm test paketini çalıştırdığında
`tests/test_neo4j_store.py` içindeki testler `sifirla()` çağırarak **Neo4j grafını
siler**. Bu, testleri çalıştırdıktan sonra `sut build-graph` ile grafı yeniden
doldurmadan `--mod graph` sorgusu atarsanız boş sonuç (`Hicbir parca bulunamadi`) almanıza
yol açar — bu projede bu hataya iki kez düşüldü. Günlük geliştirme sırasında grafı
korumak için yavaş/Neo4j testlerini atlayın:

```bash
uv run pytest -m "not yavas and not neo4j"
```

Tam paketi (Neo4j'i sıfırlayanlar dahil) çalıştırdıysanız, tekrar sorgulamadan önce
`uv run sut build-graph` ile grafı yeniden kurun.

## 4. Ayrıştırma sonuçları

`uv run sut parse` çalıştırıldığında SUT PDF'inden **499 madde** kabul edilir,
`madde_no` çakışması **0**'dır. Seviye dağılımı (madde numarasındaki nokta sayısına
göre hiyerarşi derinliği):

| Seviye | Madde sayısı |
|---|---|
| 2 | 37 |
| 3 | 186 |
| 4 | 157 |
| 5 | 104 |
| 6 | 12 |
| 7 | 3 |

**1 otomatik düzeltme:** `2.4.4.İ.1-4` → `2.4.4.İ-1-4`. Bu, resmî belgedeki bir yazım
hatasıdır: dizi `2.4.4.İ-1-1` / `2.4.4.İ-1-2` / `2.4.4.İ-1-3` şeklinde `-` ayracıyla
gidiyorken bu tek madde ayracı yanlışlıkla `.` olarak yazılmış. Ayrıştırıcı bunu tespit
edip düzeltiyor; ham/düzeltilmiş çift `data/reports/duzeltilen_numaralar.tsv`
dosyasında kayıtlıdır.

**Reddedilen adaylar** (`data/reports/reddedilen_adaylar.tsv`), gerekçeye göre:

| Gerekçe | Sayı |
|---|---|
| `seviye<2` | 983 |
| `kucuk_harf_baslangic` | 20 |
| `noktalama_baslangic` | 12 |
| `fikra_isareti` | 3 |
| `sira_disi` | 3 |
| `tekrar_bos_govde` | 1 |

**3 `sira_disi` reddin neden doğru olduğu:** `3.500 (üçbinbeşyüz) TL` ve `2.000 IU HBIg`
ifadeleri madde numarası deseniyle eşleşen ama aslında binlik ayracı kullanılmış para/doz
tutarlarıdır — madde değildir, doğru şekilde reddedilmiştir. `4.4.1` ise gerçek bir
madde numarası olmakla birlikte, `6.3.3` maddesinin içinde geçici hüküm olarak
*tekrar* geçtiği için ikinci geçişi reddedilir (ilk geçişi zaten kabul edilmiştir).

**`tekrar_bos_govde` (1 adet):** `5.3.1` madde numarası belgede iki kez geçiyor; ilki
`(Değişik:RG-...)` etiketiyle işaretlenmiş, gövdesiz eski başlık satırı (değişiklikten
önceki başlığın kalıntısı), ikincisi asıl gövdeli madde. Boş gövdeli ilk geçiş
reddedilir.

## 5. Graf şeması

```
(:Madde {madde_no, baslik, seviye, ham_metin})
      │
      │ ALT_MADDESI  (üst madde -> alt madde, hiyerarşi)
      ▼
(:Madde)
      │
      │ PARCASI  (chunk -> ait olduğu madde)
      ▲
(:Chunk {chunk_id, madde_no, sira, metin, embedding})
```

- `Madde` düğümleri: 499 adet, madde numarasına göre benzersiz.
- `ALT_MADDESI` ilişkisi: 459 adet (499 değil). Aradaki 40 fark, `ust_madde_no`'su
  grafta bir düğüm olarak bulunmayan maddelerden kaynaklanır: bölüm kökleri (`1`..`6`)
  belgede başlık olarak yazılmaz — "BİRİNCİ BÖLÜM" gibi ifadeler düz metindir, madde
  numarası taşımaz — bu yüzden en üst seviyedeki (`seviye=2`) maddelerin köke bağlayan
  bir `ALT_MADDESI` kenarı yoktur.
- `Chunk` düğümleri: 1735 adet, her biri `madde_no` ile hangi maddeye ait olduğunu
  taşır (bu, düz RAG'in `duz-N` chunk'larından temel farkı).
- Vektör indeksi: `chunk_embedding`, durum `ONLINE`.

Örnek Cypher sorguları:

```cypher
// Bir maddenin tüm alt ağacı
MATCH (m:Madde)-[:ALT_MADDESI*0..]->(:Madde {madde_no: "4.2.6"})
RETURN m.madde_no, m.baslik ORDER BY m.madde_no;

// Bir chunk'tan üst maddelere
MATCH (c:Chunk {chunk_id: "4.2.6.A-1#0"})-[:PARCASI]->(m)-[:ALT_MADDESI*1..2]->(a)
RETURN m.madde_no, collect(a.madde_no);

// En derin maddeler
MATCH (m:Madde) RETURN m.seviye, count(*) ORDER BY m.seviye;
```

## 6. KG vs RAG — gözlemler

Bu bölüm `docs/karsilastirma-ornekleri.md` içindeki 5 sorunun **gerçek** `sut compare`
çıktılarına dayanır (uydurma değildir). Tam çıktılar ve soru bazlı gözlemler o dosyada;
burada üç eksende özetleniyor.

### Kaynak gösterilebilirlik

Düz RAG bir parça bulduğunda `duz-848 (skor 0.90)` der — bu chunk'ın tebliğin hangi
maddesinden geldiğini pipeline bilmez, çünkü düz chunk'lama madde sınırını tanımadan
sabit karakter uzunluğuyla böler. GraphRAG aynı içeriği `4.2.6.A-1 (skor 0.95)` olarak
etiketler, çünkü her `Chunk` düğümü kendi `madde_no`'sunu taşır. Hukuki bir metinde
("bu hüküm hangi maddeye dayanıyor?") bu fark tek başına belirleyicidir — 5 sorunun
hepsinde GraphRAG doğru madde numarasını isimlendirebildi, düz RAG hiçbirinde.

### Bağlam bütünlüğü

`4.2.6.A-1` maddesi (çocuklarda somatropin kullanım ilkeleri) tek başına okunduğunda
raporun geçerlilik süresini söylemez; bu bilgi üst maddede (`4.2.6.A`: "Rapor, en fazla
1 yıl süreyle geçerli...") yazılıdır. GraphRAG, ata-genişletmesi sayesinde bu üst
maddeyi otomatik bağlama ekler (Q1'de ata zinciri `4.2.6.A-1 ← 4.2.6.A ← 4.2.6`) ve
gerçek Ollama çıktısında da bu görülüyor:

> "Çocuklarda rapor, çocuk endokrinolojisi ve metabolizma hastalıkları uzman hekimi
> tarafından hazırlanır (4.2.6.B-1). Erişkinlerde ise erişkin endokrinoloji uzman
> hekimi veya iç hastalıkları uzman hekimi tarafından rapor düzenlenir (4.2.6.A-2)."

Düz RAG bunu yapısal olarak göremez; üst madde metnini bulup bulamaması tamamen vektör
benzerliğine bağlıdır, garanti değildir.

### Maliyet

GraphRAG bir ayrıştırıcı (`parse.py`, `numara.py`), bir graf veritabanı (Neo4j, Docker)
ve bir şema (Madde/Chunk/ALT_MADDESI/PARCASI) bakımı gerektirir; `build-graph` adımı
hem ayrıştırma kalitesine hem de doğru `ust_madde_no` çözümlemesine bağımlıdır. Düz RAG
otuz satır kodla (`chunking.py`'deki `duz_chunkla` + Chroma) kurulur, hiçbir yapı
varsayımı yapmaz. **Yapısı zayıf ya da hiyerarşisi olmayan korpuslarda (ör. serbest
metin dokümanlar, forum arşivleri) bu ek maliyet karşılığını vermez** — GraphRAG'in
kazancı doğrudan kaynağın ne kadar iyi hiyerarşik olduğuna bağlıdır; SUT gibi madde
numaralı bir mevzuat metni bu yatırımı haklı çıkarıyor, yapısız bir metin çıkarmaz.

### Dürüst değerlendirme — düz RAG'in eşit ya da daha iyi olduğu sorular

5 sorunun 3'ünde GraphRAG üstün, 1'inde fiilen berabere, **1'inde düz RAG daha
çeşitli/az gürültülü sonuç verdi**:

- **"IVF tedavisinde kayıtların tutulması..."** — her iki pipeline de aynı doğru
  paragrafı 1. sırada, neredeyse aynı metinle buldu. Fark yalnızca etiketlemede
  (`duz-338` vs `2.4.4.İ-1-4`); cevabın içeriği değişmedi.
- **"Laron sendromunda mecasermin tedavisi ne zaman sonlandırılır?"** — GraphRAG'in
  2-4. sıraları, 161.000 karakterlik dev `4.2.14.C` maddesinin (77 parçaya bölünmüş)
  üç ayrı, konuyla alakasız chunk'ıyla dolduruldu. Bu madde gömme uzayında yoğun bir
  küme oluşturduğu için yanlışlıkla üst sıralara sızıyor. Düz RAG'in alakasız
  parçaları (lenalidomid, NMOSB, LEMS, SMA) en azından birbirinden bağımsız konulardan
  geldi — GraphRAG'de olduğu gibi tek bir yanlış maddenin üç kez tekrarıyla bağlamın
  büyük kısmı boşa harcanmadı. Bu, madde-boyu chunk'lamanın kendi zaafı: aşırı büyük
  bir maddenin çok sayıda chunk'a bölünmesi, o maddeyi arama sonuçlarında olduğundan
  fazla temsil ettirebiliyor.

Tam soru bazlı çıktılar ve her sorunun kazananı için bkz. `docs/karsilastirma-ornekleri.md`.

## 7. Bilinen sınırlar

- **Aşırı büyük tek maddeler:** `4.2.14.C` ("Özel düzenleme yapılan ilaçlar") tek
  başına 161.000 karakter ve numaralı alt maddesi yok; `MADDE_CHUNK_SERT_TAVAN` (2400
  karakter) ile 77 parçaya bölünüyor. Bent düzeyi (`a)`, `b)`, `1)`, `2)`...) grafta
  ayrı düğüm olarak temsil edilmiyor — yalnızca madde seviyesinde durduruluyor. Bu
  sınır, yukarıdaki Laron/mecasermin örneğinde arama gürültüsü olarak gözlemlendi.
- **Mevzuat değişiklik etiketleri yapılandırılmamış:** `(Değişik:RG-.../...)`,
  `(Ek:RG-.../...)`, `(Mülga:RG-.../...)` gibi ibareler düz metin olarak madde
  gövdesinde kalıyor; ayrı bir "değişiklik geçmişi" ilişkisi/düğümü yok. Zaman
  boyutu (hangi hüküm hangi tarihte yürürlüğe girdi) modellenmiyor.
- **EK listeleri kapsam dışı:** EK-2/B, EK-2/C gibi ekler ayrı belgelerde olduğu için
  bu projeye dahil edilmedi; madde metinlerindeki "SUT eki EK-2/C Listesi" gibi
  referanslar çözümlenmiyor.
- **Düz RAG'in madde-körlüğü kasıtlı:** Düz RAG chunk'ları cümle sınırına yaslanıyor
  (`chunking.py`), ama madde sınırını hiç tanımıyor. Bu, GraphRAG ile adil bir kontrol
  grubu karşılaştırması sağlamak için bilinçli bir tasarım tercihi — "yapıyı hiç
  kullanmazsan ne kaybedersin" sorusuna cevap vermek için var.

## Testler

```bash
uv run pytest -v                        # tum paket (Neo4j'i sifirlar, sonra build-graph gerekir)
uv run pytest -m "not yavas and not neo4j"   # hizli, gunluk gelistirme icin
```

115+ test geçiyor. `yavas` işareti gerçek PDF/model indirmesi gerektiren testleri,
`neo4j` işareti çalışan bir Neo4j instance'ı gerektiren (ve grafı sıfırlayan) testleri
kapsar.
