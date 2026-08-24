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
   │ Chroma (1771 chunk) │      │ Neo4j (499 Madde,         │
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

### 2.1 Kaynak PDF'i yerleştirin (zorunlu ilk adım)

**Bu repo SUT PDF'ini içermez.** `data/raw/.gitignore` onu dışlar; kaynak belge SGK'nın
yayımladığı bir mevzuat metnidir ve yeniden dağıtımı bu projenin işi değildir. Temiz bir
klonda `data/raw/` klasörü boştur, dolayısıyla `uv run sut parse` çalıştırmadan önce
PDF'i kendiniz koymalısınız:

```bash
# SGK Sağlık Uygulama Tebliği'nin (SUT) tam metnini PDF olarak edinin
# (SGK / Resmî Gazete yayımı, bu projede kullanılan sürüm 257 sayfa)
cp /indirdiginiz/yer/sut.pdf data/raw/sgk.pdf
```

Dosya adı **tam olarak `sgk.pdf`** olmalıdır (yol `sut_kg/config.py` içindeki `HAM_PDF`
sabitiyle belirlenir; başka bir ad/yol kullanacaksanız orayı değiştirin). PDF yoksa
`uv run sut parse` ham bir `FileNotFoundError` yerine ne yapmanız gerektiğini anlatan
bir mesajla çıkar.

Aşağıdaki tüm sayılar (499 madde, 1771 düz chunk, 1735 madde chunk'ı) bu 257 sayfalık
sürümle ölçülmüştür; farklı bir SUT sürümüyle sayılar değişir.

### 2.2 Neo4j

`.env` içindeki `NEO4J_PASSWORD` docker-compose'daki ile eşleşmeli (varsayılan
`sutsutsut`). Docker Desktop'ı açıp Neo4j'i ayağa kaldırın:

```bash
docker compose up -d
```

Neo4j konsolu: http://localhost:7474 (kullanıcı `neo4j`, şifre `.env`'deki).

### 2.3 Ollama (opsiyonel, yerel LLM üretimi için)

`sut ask` / `sut compare` komutları
varsayılan olarak `extractive` üretici kullanır (LLM gerektirmez, getirilen parçaları
olduğu gibi listeler). `--generator ollama` ile gerçek bir LLM cevabı üretmek isterseniz
[Ollama](https://ollama.com)'yı kurup modeli çekin:

```bash
ollama pull qwen3:8b
```

`.env` içindeki `OLLAMA_URL` (varsayılan `http://localhost:11434`) ve `OLLAMA_MODEL`
(varsayılan `qwen3:8b`) bu kuruluma göre ayarlı.

Ollama çalışmıyorsa (ya da yapılandırılan model çekilmemişse) `--generator ollama`
**hata verip çıkmaz**: `uretici_sec` bir `UYARI` basar (`ollama serve` / `ollama pull
qwen3:8b` önerisiyle) ve sessizce `extractive` üreticiye düşer. Yani komut yine çalışır,
ama aldığınız çıktı LLM cevabı değil, getirilen parçaların listesi olur — karşılaştırma
sonuçlarını yorumlarken bu ayrımı gözden kaçırmayın. `extractive` her zaman çalışır.

Ollama süreç ortasında ölürse (üretim sırasında) `compare` bir modu kaybetse bile
diğerini çalıştırmaya devam eder ve her iki modun retrieval sonucu yine basılır.

## 3. Çalıştırma sırası

```bash
# Ön koşul: data/raw/sgk.pdf yerinde olmalı (bkz. §2.1)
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

Bu bölüm `docs/karsilastirma-ornekleri.md` içindeki **gerçek** koşuların çıktısına
dayanır (uydurma değildir). Sayılar `qwen3:8b` (Ollama, `temperature=0.1`), `k=5`,
Chroma 1771 chunk / Neo4j 1735 chunk ile ölçülmüştür.

**Önce bir metodoloji uyarısı.** Bu projede iki farklı koşu var ve ölçtükleri şey aynı
değil. Varsayılan `extractive` üretici yalnızca `baglam.getirilenler` listesini
biçimlendirir; `baglam.metin`'e **hiç bakmaz**. GraphRAG'in bütün graf katkısı (ata
metinleri, kardeş başlıkları) ise sadece `baglam.metin` içinde yaşar. Yani extractive
koşusu grafın katkısını **ölçemez**, yalnızca top-k etiketlemesini karşılaştırır.
Aşağıdaki değerlendirme `--generator ollama` koşusuna dayanır.

### Kaynak gösterilebilirlik — iddianın dürüst hâli

Düz RAG bir parça bulduğunda `duz-848 (skor 0.90)` der; bu chunk'ın hangi maddeden
geldiğini pipeline **bilmez**. GraphRAG aynı içeriği `4.2.6.A#0 (skor 0.95)` diye
etiketler, çünkü her `Chunk` düğümü kendi `madde_no`'sunu taşır.

Ama şu abartılı bir iddia olurdu: *"düz RAG kaynak gösteremez."* Gerçek ölçüm:

> **1771 düz chunk'ın 424'ünde (%24) gövdede, `maddeler.jsonl`'de gerçekten var olan bir
> madde numarasıyla başlayan literal bir başlık satırı bulunuyor.**

Örneğin `duz-838` parçası birebir `4.2.6 - Büyüme bozuklukları` ve `4.2.6.A - Büyüme
hormonu bozuklukları` satırlarını içeriyor. LLM bunu metinde görür ve alıntılar. Nitekim
Ollama koşusunda **düz RAG 6 sorunun 5'inde çözülebilir bir madde numarası verdi**
(`4.2.6.A`, `4.2.6.B`, `2.4.4.L`, `2.4.4.D-1-1-…`, `2.4.4.İ.1-4`).

Doğru ifade şudur: **düz RAG madde kimliğini yapısal olarak taşımaz.** Kimlik metinde
tesadüfen görünürse alıntılanabilir; görünmezse kaybolur — ve model uydurur. Bu, ölçümde
somut olarak gerçekleşti:

- **Q5 (diyaliz yetkili sunucular):** getirilen 5 chunk'ın hiçbirinde madde başlığı
  yoktu. Model metindeki dipnot işaretlerini madde sandı: *"4) ve 94) maddelerine
  göre…"*. GraphRAG aynı soruda `1.4.2.A` / `1.4.2.B` verdi.
- **Q4 (IVF):** belgedeki başlık satırı `2.4.4.İ.1-4` yazım hatasını taşıyor. LLM her
  iki modda da metinde gördüğü **hatalı** biçimi alıntıladı; ancak GraphRAG'in
  `Bulunan maddeler` alanı — LLM'den bağımsız, `chunk.madde_no`'dan gelen yapısal alan —
  ayrıştırıcının düzelttiği `2.4.4.İ-1-4` değerini verdi.

Yani GraphRAG'in avantajı "LLM daha iyi atıf yapar" değil: **kimlik üretim katmanının
dışında, veri modelinde durur.** `Bulunan maddeler` alanı 6/6 soruda doğru ve tamdı;
metnin nereden kesildiğinden, LLM'in ne yaptığından ve belgedeki yazım hatalarından
bağımsızdır.

### Bağlam bütünlüğü — ata genişletmesi ölçüldü, cevabı değiştirmedi

Grafın somut katkısı ölçülebilir bir büyüklüktür:
`GRAF_EKLENTISI = len(baglam.metin) − Σ len(getirilen chunk metinleri)`.

| Soru | Çekirdek | GRAF_EKLENTISI | Oran |
|---|---|---|---|
| Ev hemodiyalizi (`2.4.4.D-1-1`) | 1292 | **3571** | +276% |
| Epidural (`2.4.4.L`) | 3200 | 1696 | +53% |
| Büyüme hormonu (`4.2.6.*`) | 2471 | 1559 | +63% |
| Laron/mecasermin | 8723 | 18 | +0.2% (tavan aşıldı, atalar kırpıldı) |

Ama **eklenen metin cevabı değiştiriyor mu?** Bunu ayrıca test ettik: aynı soru, aynı
model, aynı top-k, tek fark ata genişletmesinin kapatılması. Bu ablasyon `--ata-seviye`
bayrağıyla tekrarlanabilir — aşağıdaki sayılar bu komutla yeniden üretilebilir:

```bash
# ata genisletmesi acik (varsayilan 2 seviye)
uv run sut ask "Ev hemodiyalizi tedavisi hangi koşullarda ödenir?" --mod graph --generator ollama

# ata genisletmesi kapali (ablasyon)
uv run sut ask "Ev hemodiyalizi tedavisi hangi koşullarda ödenir?" --mod graph --generator ollama --ata-seviye 0
```

Ölçülen bağlam boyutları (`--ata-seviye` değerine göre):

| `--ata-seviye` | bağlam | çekirdek | graf eklentisi | eklenen atalar |
|---|---|---|---|---|
| 2 (varsayılan) | 4863 | 1292 | **3571** | `2.4.4.D`, `2.4.4.D-1` |
| 1 | 4828 | 1292 | 3536 | `2.4.4.D-1` |
| 0 (ablasyon) | 1300 | 1292 | 8 | — |

Üç soru üzerinde koşuldu:

1. **Ev hemodiyalizi** (bağlam 4863 → 1300; atalar çekirdeğin 2,7 katı): cevabın özü
   değişmedi. Değişen tek şey atıf biçimi — ata bloğu başlığı geri getirdiği için model
   çıplak fıkra numarası `(6) (7) (8)` yerine `2.4.4.D-1-1-6/7/8` yazabildi.
2. **Büyüme hormonu** (bağlam 4030 → 3262): cevap değişmedi. Üstelik "en fazla 1 yıl
   süreyle geçerlidir" hükmü **yalnızca atasız koşuda** çıktı.
3. **Çocuk Kronik Hepatit C** (bağlam 4266 → 2220; ata başlığı literal olarak "genel
   hükümler"): cevap pratikte birebir aynı.

**Negatif sonuç, olduğu gibi bırakılmıştır: test edilen üç soruda da ata genişletmesi
cevabın özünü değiştirmedi.** Ölçülebilir tek etkisi atıf kalitesiydi.

Bunun mekanik nedeni görülebilir: `graph_rag.py` çekirdekte zaten bulunan atayı tekrar
eklemez, ve vektör araması derin bir alt maddeyi bulduğunda üst maddesini de sıklıkla
top-k'ya sokar. Ata gerçekten yeni metin eklediğinde bile bu metin çoğunlukla üst
başlığın *çerçeve* cümleleri olur — cevabı taşıyan hüküm değil.

> **Bu README'nin önceki sürümü burada iki hata yapıyordu ve düzeltilmiştir:** (1) "5
> sorunun hepsinde GraphRAG doğru madde numarasını isimlendirebildi, düz RAG hiçbirinde"
> deniyordu — gerçek Ollama koşusunda düz RAG 6 sorunun 5'inde madde numarası verdi. (2)
> Amiral gemisi örnek olarak `4.2.6.A`'daki "1 yıl geçerli" hükmünün ancak ata
> genişletmesiyle bağlama girdiği iddia ediliyordu — oysa `4.2.6.A` doğrudan top-1
> chunk, düz RAG de aynı cümleyi getiriyor (`duz-848` tam olarak "Bu rapor en fazla 1
> yıl süreyle geçerli olacaktır." ile bitiyor), ve atalar kapatıldığında model o hükmü
> yine söylüyor.

### Maliyet

GraphRAG bir ayrıştırıcı (`parse.py`, `numara.py`), bir graf veritabanı (Neo4j, Docker)
ve bir şema (Madde/Chunk/ALT_MADDESI/PARCASI) bakımı gerektirir; `build-graph` adımı
hem ayrıştırma kalitesine hem de doğru `ust_madde_no` çözümlemesine bağımlıdır. Düz RAG
otuz satır kodla (`chunking.py`'deki `duz_chunkla` + Chroma) kurulur, hiçbir yapı
varsayımı yapmaz.

Bu ölçümlerin ışığında maliyet/fayda dengesi şöyle okunmalı: bu korpusta, bu ayarlarda
(`k=5`, `BAGLAM_TAVANI=6000`) yatırımın karşılığını veren şey **ata genişletmesi değil,
yapısal kimliktir**. "Hangi maddeye dayanıyor?" sorusuna güvenilir cevap gerektiren
hukuki/mevzuat kullanımında bu tek başına belirleyicidir; cevabın *içeriği* için
GraphRAG'in bu koşuda ispatlanmış bir üstünlüğü yok. **Yapısı zayıf ya da hiyerarşisi
olmayan korpuslarda (serbest metin, forum arşivleri) bu ek maliyet karşılığını
vermez.**

### Dürüst değerlendirme — düz RAG'in eşit ya da daha iyi olduğu sorular

Ollama koşusunda cevap kalitesi ekseninde skor **2 düz RAG / 2 GraphRAG / 2 berabere**:

- **"Laron sendromunda mecasermin tedavisi ne zaman sonlandırılır?" — düz RAG kazandı.**
  GraphRAG "Verilen bağlamda belirtilmemiş." dedi; düz RAG doğru cevabı verdi (tahmini
  GFR'de açıklanamayan azalma, `4.2.6.B`). Sebep: GraphRAG'in 2-4. sıraları 161.000
  karakterlik dev `4.2.14.C` maddesinin (77 parçaya bölünmüş) üç ayrı, alakasız
  chunk'ıyla doldu. Bu madde gömme uzayında yoğun bir küme oluşturduğu için üst sıralara
  sızıyor. Dahası bağlam 8723 karaktere şişince `_baglami_kur` önce kardeş başlıklarını,
  sonra **bütün ataları** attı — grafın katkısı tam da onu isteyeceğimiz yerde sıfırlandı.
  Düz RAG'in alakasız parçaları (lenalidomid, NMOSB, LEMS, SMA) en azından birbirinden
  bağımsız konulardandı.
- **"Ev hemodiyalizi tedavisi hangi koşullarda ödenir?" — düz RAG kazandı.** Düz RAG
  sekiz koşulu sayarak cevapladı; GraphRAG üçünü. GraphRAG'in top-5'i tek maddenin
  (`2.4.4.D-1-1`) beş chunk'ıydı ve bağlamın %73'ü ata metnine gitti — ata metni ise
  cevaba yeni hüküm eklemedi. Düz chunk'lama, madde sınırını tanımadığı için aynı
  bağlam bütçesini daha fazla farklı hükme harcadı.
- **"IVF kayıtların tutulması" ve "Epidural hangi madde" — berabere.** İçerik aynı; fark
  yalnızca kimliğin nereden geldiğinde (metin vs. `chunk.madde_no`).

Tam soru bazlı çıktılar, ablasyon transkriptleri ve arşivlenmiş extractive koşusu için
bkz. `docs/karsilastirma-ornekleri.md`.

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
  kullanmazsan ne kaybedersin" sorusuna cevap vermek için var. Not: bu körlük
  *yapısaldır*, metinsel değil — düz chunk'ların %24'ü yine de gövdesinde bir madde
  başlığı taşır (bkz. §6).
- **Ata genişletmesinin faydası ispatlanmadı:** §6'daki ablasyon testinde ata
  genişletmesi üç sorunun hiçbirinde cevabın özünü değiştirmedi; ölçülebilir tek etkisi
  atıf kalitesiydi. İki mekanik sebep var: (a) `graph_rag.py` çekirdekte zaten bulunan
  atayı tekrar eklemez ve vektör araması üst maddeyi sıklıkla zaten top-k'ya sokar;
  (b) `BAGLAM_TAVANI` (6000) aşıldığında kırpma sırası önce kardeş başlıklarını, sonra
  **bütün ataları** atar — Laron sorusunda grafın katkısı tam da bu yüzden 18 karaktere
  düştü. Ata genişletmesinden fayda beklenen bir kurulumda kırpma stratejisinin
  (çekirdek chunk'ları da kırpmak, ya da atayı özetlemek) yeniden düşünülmesi gerekir.
- **Karşılaştırma 6 soruluk, istatistiksel değil:** Sonuçlar altı soru üzerinde tek bir
  modelle (`qwen3:8b`, `temperature=0.1`) alınmıştır. "2 düz / 2 graf / 2 berabere"
  skoru bir eğilim göstergesidir, ölçülmüş bir başarı oranı değil.

## Testler

```bash
uv run pytest -v                        # tum paket (Neo4j'i sifirlar, sonra build-graph gerekir)
uv run pytest -m "not yavas and not neo4j"   # hizli, gunluk gelistirme icin
```

**124 test geçiyor.** `yavas` işareti gerçek PDF/model indirmesi gerektiren testleri,
`neo4j` işareti çalışan bir Neo4j instance'ı gerektiren (ve grafı sıfırlayan) testleri
kapsar.
