# Karşılaştırma: Düz RAG, Graf Çekirdeği ve Text-to-Cypher

Bu belge 9 Eylül 2026 tarihinde güncel mimariyle alınmış retrieval çıktısını kaydeder.
Eski sabit ata/kardeş traversal sonuçlarının yerine soruya özel Text-to-Cypher kullanılır.

## Deney düzeni

- Kaynak: 257 sayfalık SUT PDF'i
- Düz depo: Chroma, 1771 chunk
- Graf depo: Neo4j, 499 `Madde`, 1735 `Chunk`, 459 `ALT_MADDESI`
- Embedding: `intfloat/multilingual-e5-base`
- Text-to-Cypher: Ollama `qwen3:8b`, temperature 0
- `k=5`, graf sonuç limiti 20
- Son yanıt üretici: `extractive`

Üç aşama ölçülür:

1. **Düz RAG:** Chroma top-k.
2. **Graf çekirdeği:** Neo4j top-k; Text-to-Cypher kapalı.
3. **T2C genişletmesi:** Aynı graf çekirdeklerinden üretilen Cypher'ın eklediği maddeler.

`extractive` üretici genişletilmiş bağlamdan yeni cevap sentezlemediği için bu deney
“hangi pipeline daha doğru cevap verdi?” testi değildir. Kimlik, bağlam kapsamı,
üretilen yol ve gecikme karşılaştırmasıdır.

## Özet

| # | Soru | Düz karakter | Çekirdek karakter | T2C karakter | Yeni madde | T2C |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Ev hemodiyalizi koşulları | 3505 | 1300 | 1300 | 0 | 8.45 sn |
| 2 | Büyüme hormonu raporu | 3516 | 2499 | 4852 | 2 | 7.64 sn |
| 3 | Laron/mecasermin sonlandırma | 3191 | 8741 | 8741 | 0 | 8.55 sn |
| 4 | IVF kayıt sorumluluğu | 3363 | 2249 | 5519 | 2 | 10.01 sn |
| 5 | Diyaliz yetkili sunucuları | 3310 | 3595 | 5656 | 4 | 10.97 sn |
| 6 | Epidural maddenin yeri | 3300 | 3218 | 3218 | 0 | 17.35 sn |

Not: Cypher sonuç döndürse bile bağlam tavanı veya çekirdek tekrarları nedeniyle
son bağlama yeni madde eklenmeyebilir.

## Soru bazlı çıktılar

### 1. Ev hemodiyalizi tedavisi hangi koşullarda ödenir?

**Düz top-k:** `duz-247` (0.900), `duz-249` (0.887), `duz-248` (0.885),
`duz-246` (0.865), `duz-611` (0.861)

**Graf top-k:** `2.4.4.D-1-1#6` (0.946), `#1` (0.941), `#7` (0.940),
`#3` (0.938), `#5` (0.937)

Model alt maddeleri arayan şu yolu seçti:

```cypher
MATCH (cekirdek:Madde)
WHERE cekirdek.madde_no IN $madde_nolari
MATCH (m)-[:ALT_MADDESI*1..3]->(cekirdek)
RETURN DISTINCT m.madde_no AS madde_no, m.baslik AS baslik,
  m.ham_metin AS ham_metin, m.ust_madde_no AS ust_madde_no,
  m.seviye AS seviye, m.sayfa AS sayfa
ORDER BY m.seviye DESC, m.ust_madde_no DESC
LIMIT $limit
```

Top-k'nın tamamı zaten yaprak niteliğindeki `2.4.4.D-1-1` maddesine aitti. Bu yönde
alt madde olmadığı için yeni bağlam eklenmedi. Burada T2C avantaj göstermedi.

### 2. Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?

**Düz top-k:** `duz-848` (0.896), `duz-838` (0.892), `duz-857` (0.881),
`duz-851` (0.879), `duz-854` (0.874)

**Graf top-k:** `4.2.6.A#0` (0.949), `4.2.6.A-2#5` (0.949), `4.2.6.B-1#0`
(0.932), `4.2.6.A-1#3` (0.929), `4.2.6.B-2#0` (0.928)

Üretilen alt-madde yolu `4.2.6.A-3` ve `4.2.6.A-4` maddelerini ekledi. Bağlam
2499 karakterden 4852 karaktere çıktı. Grafik top-k'da bulunmayan iki yapısal komşuyu
gerçekten geri getirdi.

### 3. Laron sendromunda mecasermin tedavisi ne zaman sonlandırılır?

**Düz top-k:** `duz-856` (0.889), `duz-1027` (0.841), `duz-1143` (0.837),
`duz-1574` (0.835), `duz-1529` (0.834)

**Graf top-k:** `4.2.6.B#0` (0.934), `4.2.14.C#12` (0.916), `#13` (0.916),
`#42` (0.915), `4.2.10.A-1#1` (0.915)

Yeni madde eklenmedi. Daha önemli bulgu: çekirdek bağlam zaten 8741 karakterdi ve
tanımlı 6000 karakterlik tavandan büyüktü. Bunun sebebi yaklaşık 161 bin karakterlik
`4.2.14.C` maddesinden üç chunk'ın top-k'ya girmesi. Mevcut kod çekirdeği koruduğu
için tavan yalnız yeni graf maddelerini engelliyor. Bu, T2C'den bağımsız bir retrieval
ve bağlam bütçesi problemidir.

### 4. IVF tedavisinde kayıtların tutulması kimin sorumluluğundadır?

**Düz top-k:** `duz-338` (0.892), `duz-335` (0.856), `duz-325` (0.852),
`duz-340` (0.847), `duz-326` (0.845)

**Graf top-k:** `2.4.4.İ-1-4#0` (0.946), `2.4.4.İ-1-2#5` (0.924),
`2.4.4.İ-1#1` (0.923), `2.4.4.İ-1-2#0` (0.922), `#4` (0.922)

T2C `2.4.4.İ-1-1` ve `2.4.4.İ-1-3` maddelerini ekledi; bağlam 2249'dan 5519
karaktere çıktı. GraphRAG ayrıca belgedeki hatalı `2.4.4.İ.1-4` yazımı yerine
düzeltilmiş, yapısal `2.4.4.İ-1-4` kimliğini taşır.

### 5. Diyaliz tedavilerinde hangi sağlık hizmeti sunucuları yetkilidir?

**Düz top-k:** `duz-23` (0.865), `duz-109` (0.864), `duz-107` (0.861),
`duz-3` (0.860), `duz-16` (0.859)

**Graf top-k:** `1.4.2.A#0` (0.931), `1.4.1.A#0` (0.928), `2.2#8` (0.927),
`1.4.2.B#0` (0.926), `1.4.1.B#0` (0.924)

Bağlama `2.2.1`, `2.2.2`, `2.2.1.A` ve `2.2.1.B` eklendi; boyut 3595'ten
5656 karaktere çıktı. Bunlar geçerli graf komşularıdır, fakat hepsinin soruya semantik
katkı yaptığı sonucu yalnız bu koşudan çıkarılamaz. Geçerli Cypher, ilgili Cypher
anlamına gelmez.

### 6. Epidural girişimler hangi maddede düzenlenmiştir?

**Düz top-k:** `duz-354` (0.845), `duz-355` (0.834), `duz-253` (0.815),
`duz-88` (0.814), `duz-323` (0.812)

**Graf top-k:** `2.4.4.L#1` (0.932), `2.4.4.L#0` (0.925), `2.4.4.L#2` (0.917),
`3.3.4.A#16` (0.904), `2.1.2.B#0` (0.902)

T2C geçerli bir alt-madde sorgusu üretti fakat yeni madde eklenmedi. Grafın buradaki
esas katkısı genişletme değil, `2.4.4.L` kimliğini doğrudan metadata olarak sunmasıdır.

## Sonuçların yorumu

### Yapısal kimlik en sağlam avantaj

Düz RAG `duz-N` kimliği taşır. Chunk içinde başlık satırı varsa model madde numarasını
metinden çıkarabilir, fakat pipeline bunu garanti etmez. GraphRAG'de her chunk'ın bağlı
olduğu `Madde` düğümü vardır. Kaynak kimliği üretim modelinden bağımsızdır.

### Text-to-Cypher koşullu değer sağlar

Altı soruda üç sonuç türü görüldü:

- Büyüme hormonu, IVF ve diyalizde yeni hiyerarşik bağlam eklendi.
- Ev hemodiyalizi ve epiduralde seçilen yönde eklenebilir komşu bulunmadı.
- Laron sorusunda çekirdek bağlam zaten tavanı aştığı için ekleme yapılamadı.

Dolayısıyla “graf genişletmesi her zaman düz RAG'den iyidir” sonucu desteklenmiyor.
Desteklenen sonuç daha dar: uygun çekirdek ve graf bağlantısı varsa T2C, sabit traversal
olmadan top-k dışındaki ilişkili maddeleri getirebilir.

### Gecikme maliyeti

Vektör retrieval yerel koşuda yaklaşık 0.02–0.50 saniye aralığındayken Text-to-Cypher
7.64–17.35 saniye sürdü. Küçük model bazen biçimsel düzeltme gerektirdiği için gecikme
değişiyor. Güvenlik doğrulaması, parametre/yol normalizasyonu ve Neo4j sözdizimi geri
bildirimi güvenilirliği artırıyor ama LLM çağrısının maliyetini kaldırmıyor.

## Tekrarlama

```bash
docker compose up -d
ollama pull qwen3:8b
uv run sut build-flat
uv run sut build-graph

uv run sut compare \
  "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?" \
  --generator extractive --graph-genislet --k 5
```

Ollama üretimi deterministik ayarlansa da donanım, model sürümü ve önbellek nedeniyle
süreler ve seçilen eşdeğer Cypher biçimi koşular arasında değişebilir. Vektör top-k
sonuçları aynı veri ve embedding modeliyle daha kararlıdır.
