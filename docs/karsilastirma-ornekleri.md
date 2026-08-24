# Karşılaştırma Örnekleri: Düz RAG vs GraphRAG

Bu dosya `sut compare` komutunun uçtan uca çıktısını belgeler. İki ayrı koşu içerir ve
**ikisinin ölçtüğü şey aynı değildir** — bu ayrım bu dosyanın en önemli bilgisidir.

## 0. Hangi koşu neyi ölçüyor

| Koşu | Komut | Ne ölçer | Ne ölçmez |
|---|---|---|---|
| **A — extractive** (arşiv, §4) | `sut compare "..."` | Yalnızca **top-k retrieval ve etiketleme**: hangi parçalar geldi, hangi kimlikle | Graf katkısını **hiç** ölçmez |
| **B — ollama** (§1–§3) | `sut compare "..." --generator ollama` | Tüm boru hattı: retrieval + graf bağlamı + LLM cevabı | — |

Bunun teknik nedeni: `ExtractiveUretici.uret()` yalnızca `baglam.getirilenler` listesi
üzerinde döner, `baglam.metin`'e **hiç bakmaz**. GraphRAG'in bütün graf katkısı (ata
metinleri, kardeş başlıkları, bağlam tavanına göre kırpma) ise sadece `baglam.metin`
içinde yaşar. Dolayısıyla extractive koşusu grafın hiçbir katkısını göremez; yalnızca
`chunk.madde_no` etiketini görür. §4'teki "3 kazandı / 1 berabere / 1 kaybetti" tablosu
bu yüzden bir **etiketleme karşılaştırmasıdır**, bir GraphRAG değerlendirmesi değil.

Bu dosyadaki asıl karşılaştırma §1'deki Ollama koşusudur.

**Koşu ortamı (§1–§3):** `qwen3:8b` (Ollama, `temperature=0.1`), embedding
`intfloat/multilingual-e5-base`, `k=5`, Chroma 1771 düz chunk, Neo4j 499 Madde /
1735 Chunk / 459 ALT_MADDESI.

**Tekrarlanabilirlik uyarısı:** retrieval (getirilen chunk'lar, skorlar, GRAF_EKLENTISI)

**Ablasyon nasıl tekrarlanır:** ata genişletmesi `--ata-seviye` bayrağıyla kapatılır.
`--ata-seviye 0` genişletmeyi tamamen devre dışı bırakır, `2` varsayılandır:

```bash
uv run sut ask "<soru>" --mod graph --generator ollama --ata-seviye 0   # ablasyon
uv run sut ask "<soru>" --mod graph --generator ollama                  # varsayilan
```
deterministiktir ve birebir tekrarlanır. LLM cevapları `temperature=0.1`'de bile
tekrarlanmaz; aynı komut yeniden koşulduğunda aynı hükümler farklı ayrıntı düzeyinde
ifade edilebilir. Aşağıdaki alıntılar tek bir koşunun kaydıdır, ortalama değildir.

**`GRAF_EKLENTISI` nedir:** `len(baglam.metin) - Σ len(getirilen.chunk.metin)`. Yani
LLM'e giden bağlamın, doğrudan getirilen top-k chunk'ların dışında kalan kısmı. Düz
RAG'de bu değer daima 28'dir (yalnızca 4 adet `\n\n---\n\n` ayracı). GraphRAG'de ata
metinleri + kardeş başlıkları buraya eklenir; **grafın somut, ölçülebilir katkısı budur.**

## 1. Ollama koşusu — altı soru, iki pipeline

Aşağıdaki çıktılar `--generator ollama` ile gerçekten üretilmiştir; alıntılar
kısaltılmadan, modelin verdiği hâliyle aktarılmıştır.

### Q1 — Ev hemodiyalizi tedavisi hangi koşullarda ödenir?

```bash
uv run sut compare "Ev hemodiyalizi tedavisi hangi koşullarda ödenir?" --generator ollama
```

**Düz RAG (Chroma)**

- Getirilen (k=5): `duz-247` (0.900), `duz-249` (0.887), `duz-248` (0.885), `duz-246` (0.865), `duz-611` (0.861)
- `Bulunan maddeler`: **(madde bilgisi yok)** — düz chunk'lar `madde_no` taşımaz
- Bağlam 3505 krk = çekirdek 3477 + 28 (yalnızca ayraçlar)
- Üretim: 108.0 sn

> CEVAP: Ev hemodiyalizi tedavisi, aşağıdaki koşulların sağlanması durumunda ödenir:  
> 1. **Uzman rapor ve izin**: Ev hemodiyalizi için gerekli uzman hekim raporu, ev hemodiyalizi uygulama izni olan merkezin erişkin/çocuk nefroloji uzman hekimi tarafından düzenlenir (madde 2.4.4.D-1-1-1).  
> 2. **Yasal uyum**: Tedaviler, "Diyaliz Merkezleri Hakkında Yönetmelik" ve Sağlık Bakanlığı'nın mevzuat hükümlerine uygun olarak yürütülür (madde 2.4.4.D-1-1-2).  
> 3. **İlaç reçetesi**: Hastaya gerekli görülen ilaçlar, SUT ve eki listelerine uygun olarak hastanın takip ve tedavisini yapan merkezlerde görevli hekimlerce reçete edilir (madde 2.4.4.D-1-1-3).  
> 4. **SUT listesi**: Ev hemodiyalizi tedavisi, SUT eki EK-2/C Listesinde yer alan "ev hemodiyalizi" puanına göre faturalandırılır ve bu listede belirtilen tüm sağlık hizmetleri, hastanın takip ve tedavisini yapan merkez tarafından sağlanmalıdır (madde 2.4.4.D-1-1-6).  
> 5. **Haftalık seans sayısı**: Haftalık seans sayısı raporunda belirtilmişse, bu süreler dikkate alınır; rapor belirtilmeden ayrı düzenlenecek ve seans sayısı değişirse yeniden rapor hazırlanır (madde 2.4.4.D-1-1-4).  
> 6. **Seans süresi**: Her bir hemodiyaliz seansı, tıbbi zorunluluklar hariç en az 4 saat sürmelidir (madde 2.4.4.D-1-1-10).  
> 7. **Tetkik ve tedavi**: Tetkikleri yaptırılmayan hastaların diyaliz tedavilerine ait ücretleri ödenmez; tetkikler ve acil durumda gerekli tedaviler fiyata dahil olup ayrı faturalandırılmaz (madde 2.4.4.D-1-1-11).  
> 8. **Ek seanslar**: Haftalık seans sayısının üzerinde uygulanan ek hemodiyaliz tedavileri Kurumca karşılanmaz (madde 2.4.4.D-1-1-8).  
> 
> **Not**: Cihaz bedelleri, bakım ve onarım giderleri Kurumca karşılanmaz (madde 2.4.4.D-1-1-7).

**GraphRAG (Neo4j)**

- Getirilen (k=5): `2.4.4.D-1-1#6` (0.946), `2.4.4.D-1-1#1` (0.941), `2.4.4.D-1-1#7` (0.940), `2.4.4.D-1-1#3` (0.938), `2.4.4.D-1-1#5` (0.937)
- `Graftan eklenen atalar`: ['2.4.4.D', '2.4.4.D-1']
- Bağlam 4863 krk = çekirdek 1292 + **GRAF_EKLENTISI 3571**
- Üretim: 103.3 sn

> Ev hemodiyalizi tedavisi, SUT eki EK-2/C Listesinde yer alan "ev hemodiyalizi" puanı esas alınarak faturalandırılır (2.4.4.D-1-1-6). Ayrıca, sağlık raporunda belirtilen haftalık seans sayısının üzerinde uygulanan ek tedavi bedelleri Kurumca karşılanmaz (2.4.4.D-1-1-8). Ancak, ev hemodiyalizi için hastanın evine diyaliz merkezince kurulmuş cihazın bedeli, bakım, onarım ve yedek parça bedelleri Kurumca karşılanmaz (2.4.4.D-1-1-7). Bu durumda, tedavinin ödenmesi için raporla belirlenen seans sayısının altında ve EK-2/C Listesinde yer alan hizmetlerin sağlanması gerekmektedir.


### Q2 — Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?

```bash
uv run sut compare "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?" --generator ollama
```

**Düz RAG (Chroma)**

- Getirilen (k=5): `duz-848` (0.896), `duz-838` (0.892), `duz-857` (0.881), `duz-851` (0.879), `duz-854` (0.874)
- `Bulunan maddeler`: **(madde bilgisi yok)** — düz chunk'lar `madde_no` taşımaz
- Bağlam 3516 krk = çekirdek 3488 + 28 (yalnızca ayraçlar)
- Üretim: 146.0 sn

> CEVAP: Büyüme hormonu tedavisi için rapor, hastanın yaş grubuna göre endokrinoloji uzman hekiminin yer aldığı sağlık kurulu raporu ile bu hekimlerce reçete edilmesi halinde bedeli ödenir. (4.2.6.A (1)) Ayrıca, erişkin endokrinoloji veya iç hastalıkları uzman hekimleri tarafından reçete edildiğinde bedeli ödenecektir. (4.2.6.A (5))  
> 
> **Madde numaraları:** 4.2.6.A (1), 4.2.6.A (5)

**GraphRAG (Neo4j)**

- Getirilen (k=5): `4.2.6.A#0` (0.949), `4.2.6.A-2#5` (0.949), `4.2.6.B-1#0` (0.932), `4.2.6.A-1#3` (0.929), `4.2.6.B-2#0` (0.928)
- `Graftan eklenen atalar`: ['4.2', '4.2.6', '4.2.6.A', '4.2.6.B']
- Bağlam 4030 krk = çekirdek 2471 + **GRAF_EKLENTISI 1559**
- Üretim: 93.2 sn

> Cevap: Büyüme hormonu tedavisi için rapor, hastanın yaş grubuna göre farklı uzman hekimler tarafından düzenlenmelidir. Çocuklarda rapor, **çocuk endokrinolojisi ve metabolizma hastalıkları uzman hekimi** tarafından hazırlanır (4.2.6.B maddesi). Erişkinlerde ise **erişkin endokrinoloji uzman hekimi** veya **iç hastalıkları uzman hekimi** tarafından rapor düzenlenmelidir (4.2.6.A-2 maddesi). Rapor, ilacın kullanım dozu, uygulama planı, süresi ve başlama kriterleri gibi detaylar içermelidir (4.2.6.B-1 maddesi).


### Q3 — Laron sendromunda mecasermin tedavisi ne zaman sonlandırılır?

```bash
uv run sut compare "Laron sendromunda mecasermin tedavisi ne zaman sonlandırılır?" --generator ollama
```

**Düz RAG (Chroma)**

- Getirilen (k=5): `duz-856` (0.889), `duz-1027` (0.841), `duz-1143` (0.837), `duz-1574` (0.835), `duz-1529` (0.834)
- `Bulunan maddeler`: **(madde bilgisi yok)** — düz chunk'lar `madde_no` taşımaz
- Bağlam 3191 krk = çekirdek 3163 + 28 (yalnızca ayraçlar)
- Üretim: 161.6 sn

> Laron sendromunda mecasermin tedavisi, tahmini GFR’de açıklanamayan azalma durumunda sonlandırılır.  
> **Cevap:** 4.2.6.B - (1) maddeye dayanarak, tahmini GFR’de açıklanamayan azalma durumunda tedavi sonlandırılır.

**GraphRAG (Neo4j)**

- Getirilen (k=5): `4.2.6.B#0` (0.934), `4.2.14.C#12` (0.916), `4.2.14.C#13` (0.916), `4.2.14.C#42` (0.915), `4.2.10.A-1#1` (0.915)
- `Graftan eklenen atalar`: ['4.2', '4.2.10', '4.2.10.A', '4.2.14', '4.2.6']
- Bağlam 8741 krk = çekirdek 8723 + **GRAF_EKLENTISI 18**
- Üretim: 104.1 sn

> Verilen bağlamda belirtilmemiş.


### Q4 — IVF tedavisinde kayıtların tutulması kimin sorumluluğundadır?

```bash
uv run sut compare "IVF tedavisinde kayıtların tutulması kimin sorumluluğundadır?" --generator ollama
```

**Düz RAG (Chroma)**

- Getirilen (k=5): `duz-338` (0.892), `duz-335` (0.856), `duz-325` (0.852), `duz-340` (0.847), `duz-326` (0.845)
- `Bulunan maddeler`: **(madde bilgisi yok)** — düz chunk'lar `madde_no` taşımaz
- Bağlam 3363 krk = çekirdek 3335 + 28 (yalnızca ayraçlar)
- Üretim: 70.2 sn

> CEVAP: IVF tedavisinde kayıtların tutulması ve muhafazası, merkez sorumlusu ve ruhsat (uygunluk belgesi) sahibi kişilere aittir. Bu durum, **2.4.4.İ.1-4(1)** maddesinde belirtilmiştir.

**GraphRAG (Neo4j)**

- Getirilen (k=5): `2.4.4.İ-1-4#0` (0.946), `2.4.4.İ-1-2#5` (0.924), `2.4.4.İ-1#1` (0.923), `2.4.4.İ-1-2#0` (0.922), `2.4.4.İ-1-2#4` (0.922)
- `Graftan eklenen atalar`: ['2.4.4', '2.4.4.İ', '2.4.4.İ-1']
- Bağlam 2921 krk = çekirdek 2231 + **GRAF_EKLENTISI 690**
- Üretim: 67.7 sn

> CEVAP: 2.4.4.İ.1-4 (1) maddesine göre, IVF kapsamında yapılan her türlü tıbbi işlemin kaydının tutulması ve muhafazası, merkez sorumlusu ve ruhsat (uygunluk belgesi) sahibi kişilere müşterek ve müteselsilen yükümlüdür.


### Q5 — Diyaliz tedavilerinde hangi sağlık hizmeti sunucuları yetkilidir?

```bash
uv run sut compare "Diyaliz tedavilerinde hangi sağlık hizmeti sunucuları yetkilidir?" --generator ollama
```

**Düz RAG (Chroma)**

- Getirilen (k=5): `duz-23` (0.865), `duz-109` (0.864), `duz-107` (0.861), `duz-3` (0.860), `duz-16` (0.859)
- `Bulunan maddeler`: **(madde bilgisi yok)** — düz chunk'lar `madde_no` taşımaz
- Bağlam 3310 krk = çekirdek 3282 + 28 (yalnızca ayraçlar)
- Üretim: 101.6 sn

> CEVAP: 4) ve 94) maddelerine göre, diyaliz tedavilerinde yetkili sağlık hizmeti sunucuları; aynı yerleşim yerinde hemodiyaliz merkezi bulunan Sağlık Bakanlığı sağlık hizmeti sunucuları, yerleşim yeri dışındaki Sağlık Bakanlığı sağlık hizmeti sunucuları (diyaliz tedavisi yapılamaması halinde) ve sözleşmeli sağlık hizmeti sunucuları (hizmet alımı yöntemi ile diyaliz tedavisi sağlayabilenler) olmak üzere üç grupta yer alır.

**GraphRAG (Neo4j)**

- Getirilen (k=5): `1.4.2.A#0` (0.931), `1.4.1.A#0` (0.928), `2.2#8` (0.927), `1.4.2.B#0` (0.926), `1.4.1.B#0` (0.924)
- `Graftan eklenen atalar`: ['1.4', '1.4.1', '1.4.2']
- Bağlam 3786 krk = çekirdek 3567 + **GRAF_EKLENTISI 219**
- Üretim: 74.6 sn

> CEVAP: 1.4.2.A ve 1.4.2.B maddelerine göre diyaliz tedavilerinde yetkili sağlık hizmeti sunucuları; **ikinci basamak resmi sağlık hizmeti sunucuları** (1.4.2.A - 6) ve **ikinci basamak özel sağlık hizmeti sunucuları** (1.4.2.B - 3) olmak üzere **kamu ve özel diyaliz merkezleri**dir.


### Q6 — Epidural girişimler hangi maddede düzenlenmiştir?

```bash
uv run sut compare "Epidural girişimler hangi maddede düzenlenmiştir?" --generator ollama
```

**Düz RAG (Chroma)**

- Getirilen (k=5): `duz-354` (0.845), `duz-355` (0.834), `duz-253` (0.815), `duz-88` (0.814), `duz-323` (0.812)
- `Bulunan maddeler`: **(madde bilgisi yok)** — düz chunk'lar `madde_no` taşımaz
- Bağlam 3300 krk = çekirdek 3272 + 28 (yalnızca ayraçlar)
- Üretim: 52.1 sn

> CEVAP: 2.4.4.L maddesinde düzenlenmiştir.

**GraphRAG (Neo4j)**

- Getirilen (k=5): `2.4.4.L#1` (0.932), `2.4.4.L#0` (0.925), `2.4.4.L#2` (0.917), `3.3.4.A#16` (0.904), `2.1.2.B#0` (0.902)
- `Graftan eklenen atalar`: ['2.1', '2.1.2', '2.4', '2.4.4', '3.3', '3.3.4']
- Bağlam 4896 krk = çekirdek 3200 + **GRAF_EKLENTISI 1696**
- Üretim: 49.4 sn

> CEVAP: 2.4.4.L - Epidural Girişimler (Ek:RG-25/3/2017-30018)(84) maddesinde düzenlenmiştir.

## 2. Ollama koşusunun okunması

### 2.1 Kaynak gösterme — düz RAG de madde numarası veriyor

Cevaplarda geçen her madde-numarası benzeri ifadeyi `maddeler.jsonl`'e karşı denetledik
(gerçek madde numarası mı, yoksa bir maddeye fıkra numarası eklenmiş hâli mi):

| Soru | Düz RAG'in verdiği kimlik | GraphRAG'in verdiği kimlik | GraphRAG `Bulunan maddeler` (yapısal) |
|---|---|---|---|
| Q1 | `2.4.4.D-1-1-1 … -11` (doğru madde + fıkra no) | `2.4.4.D-1-1-6/7/8` | `2.4.4.D-1-1` ×5 |
| Q2 | `4.2.6.A` | `4.2.6.A-2`, `4.2.6.B`, `4.2.6.B-1` | `4.2.6.A`, `4.2.6.A-2`, `4.2.6.B-1`, `4.2.6.A-1`, `4.2.6.B-2` |
| Q3 | `4.2.6.B` | *(cevap veremedi)* | `4.2.6.B`, `4.2.14.C` ×3, `4.2.10.A-1` |
| Q4 | `2.4.4.İ.1-4` | `2.4.4.İ.1-4` | `2.4.4.İ-1-4`, `2.4.4.İ-1-2` ×3, `2.4.4.İ-1` |
| Q5 | **yok** ("4) ve 94) maddelerine göre") | `1.4.2.A`, `1.4.2.B` | `1.4.2.A`, `1.4.1.A`, `2.2`, `1.4.2.B`, `1.4.1.B` |
| Q6 | `2.4.4.L` | `2.4.4.L` | `2.4.4.L` ×3, `3.3.4.A`, `2.1.2.B` |

**Sonuç: düz RAG 6 sorunun 5'inde çözülebilir bir madde kimliği verdi.** Çünkü düz
chunk'ların gövdesi madde başlıklarını fazlasıyla taşıyor — 1771 düz chunk'ın
**424'ünde (%24)** `maddeler.jsonl`'de gerçekten var olan bir madde numarasıyla başlayan
literal bir başlık satırı bulunuyor. LLM bunu metinde görüyor ve alıntılıyor.

Ama bu **garantisiz**dir ve iki farklı biçimde bozulur:

- **Q5'te bozuldu.** Getirilen 5 chunk'ın hiçbirinde bir madde başlığı yoktu; model
  metindeki dipnot işaretlerini (`(94)`) madde numarası sandı ve "4) ve 94) maddelerine
  göre" diye uydurdu. GraphRAG aynı soruda `1.4.2.A` / `1.4.2.B` verdi.
- **Q4'te ikisi de yanlış biçimi verdi**, ama farklı sebeplerle. Belgedeki başlık satırı
  `2.4.4.İ.1-4` yazım hatasını taşıyor; ayrıştırıcı bunu `2.4.4.İ-1-4`'e düzeltiyor
  (`data/reports/duzeltilen_numaralar.tsv`). LLM her iki modda da **metinde gördüğü ham
  hatalı biçimi** alıntıladı. Ancak GraphRAG'in `Bulunan maddeler` alanı — LLM'den
  bağımsız, `chunk.madde_no` üzerinden gelen yapısal alan — **düzeltilmiş** `2.4.4.İ-1-4`
  değerini verdi.

Farkın doğru ifadesi şudur: **düz RAG madde kimliğini yapısal olarak taşımaz.** Kimlik
metinde tesadüfen görünürse LLM alıntılayabilir; chunk sınırı başlığı kestiyse veya
parça bir başlık içermiyorsa kaybolur ve model uydurabilir. GraphRAG'de kimlik
`Chunk.madde_no` alanında durur: LLM'in ne yaptığından, metnin nereden kesildiğinden ve
belgedeki yazım hatalarından bağımsız olarak 6/6 doğru ve tam.

### 2.2 Bağlam bütünlüğü — grafın kattığı metin ölçüldü

| Soru | GraphRAG çekirdek | GRAF_EKLENTISI | Oran | Eklenen atalar |
|---|---|---|---|---|
| Q1 Ev hemodiyalizi | 1292 | **3571** | +276% | `2.4.4.D`, `2.4.4.D-1` |
| Q6 Epidural | 3200 | 1696 | +53% | `2.1`, `2.1.2`, `2.4`, `2.4.4`, `3.3`, `3.3.4` |
| Q2 Büyüme hormonu | 2471 | 1559 | +63% | `4.2`, `4.2.6` (`4.2.6.A`/`4.2.6.B` zaten top-k'da) |
| Q4 IVF | 2231 | 690 | +31% | `2.4.4`, `2.4.4.İ` |
| Q5 Diyaliz | 3567 | 219 | +6% | `1.4`, `1.4.1`, `1.4.2` |
| Q3 Laron | 8723 | 18 | +0.2% | *(bağlam tavanı 6000'i aştı → atalar kırpıldı)* |

Q3 dikkate değer: dev `4.2.14.C` maddesinin üç chunk'ı bağlamı 8723 karaktere şişirdiği
için `_baglami_kur` önce kardeş başlıklarını, sonra bütün ataları attı — yani grafın
katkısı **tam da onu en çok isteyeceğimiz durumda sıfırlandı**. GraphRAG bu soruda
"Verilen bağlamda belirtilmemiş." dedi; düz RAG ise doğru cevabı verdi
(`4.2.6.B` — tahmini GFR'de açıklanamayan azalma).

### 2.3 Altı sorunun özeti (Ollama koşusu)

| # | Soru | Cevap kalitesi | Kimlik (yapısal) | Not |
|---|---|---|---|---|
| Q1 | Ev hemodiyalizi | **Düz RAG** | GraphRAG | Düz RAG 8 koşulu saydı, GraphRAG 3'ünü; ata genişletmesi (+276% metin) kapsamı artırmadı |
| Q2 | Büyüme hormonu raporu | GraphRAG (hafif) | GraphRAG | GraphRAG çocuk/erişkin ayrımını yaptı; düz RAG yalnızca genel kuralı verdi |
| Q3 | Laron/mecasermin | **Düz RAG** | GraphRAG | GraphRAG "Verilen bağlamda belirtilmemiş." dedi — dev `4.2.14.C` bağlamı doldurdu |
| Q4 | IVF kayıt sorumluluğu | Berabere | GraphRAG | Cevap içeriği aynı; LLM her iki modda da belgedeki hatalı `2.4.4.İ.1-4` biçimini alıntıladı, yalnızca yapısal alan düzeltilmiş kimliği verdi |
| Q5 | Diyaliz yetkili sunucular | GraphRAG | GraphRAG | Düz RAG dipnot işaretini madde numarası sanıp uydurdu |
| Q6 | Epidural hangi madde | Berabere | GraphRAG | İkisi de `2.4.4.L` dedi |

**Skor: 2 düz RAG, 2 GraphRAG, 2 berabere.** Yapısal kimlik ekseninde ise 6/6 GraphRAG —
ama bu, üretim katmanının değil `Chunk.madde_no` alanının başarısıdır.

Karşılaştırma extractive koşusunun sonucuyla (3 GraphRAG / 1 berabere / 1 düz) uyuşmuyor;
uyuşmaması beklenir, çünkü o koşu (§4) yalnızca etiketlemeyi ölçüyordu.

## 3. Ata genişletmesi cevabı değiştiriyor mu? (ablasyon)

`GRAF_EKLENTISI` grafın **ne kadar metin eklediğini** ölçer; bunun **cevabı değiştirip
değiştirmediğini** ölçmez. Bunu ayrıca test ettik: aynı soru, aynı model, aynı top-k —
tek fark `GraphRAG(..., ata_seviye=0)` ile ata genişletmesinin kapatılması.

### A1 — "Ev hemodiyalizi tedavisi hangi koşullarda ödenir?" (en yüksek GRAF_EKLENTISI)

Bağlam 4863 → 1300 karakter (atalar 3563 karakter, çekirdeğin 2,7 katı).

> **Atalarla:** "…SUT eki EK-2/C Listesinde yer alan 'ev hemodiyalizi' puanı esas alınarak
> faturalandırılır. … ek tedavi bedelleri Kurumca karşılanmaz. Cihaz bedelleri, bakım ve
> yedek parça bedelleri ise Kurumca karşılanmaz. **(Madde 2.4.4.D-1-1-6, 2.4.4.D-1-1-7,
> 2.4.4.D-1-1-8)**"

> **Atasız:** "…'Diyaliz Merkezleri Hakkında Yönetmelik' … uygun olarak yürütüldüğünde
> **(2)**, SUT eki EK-2/C Listesinde yer alan 'ev hemodiyalizi' puanı esas alınarak
> faturalandığında … **(6)**, cihaz bedelleri, bakım ve yedek parça bedelleri Kurumca
> karşılanmaz **(7)** … **(8)** koşullarda ödenir."

**Cevabın özü değişmedi** — aynı hükümler, aynı sırayla. Değişen tek şey **atıf
biçimi**: ata bloğu bağlama madde başlığını geri getirdiği için model çıplak fıkra
numaraları `(2) (6) (7) (8)` yerine tam madde numarası `2.4.4.D-1-1-6/7/8` yazabildi.

### A2 — "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?" (eski amiral gemisi)

Bağlam 4030 → 3262 karakter. Eklenen atalar yalnızca `4.2` ve `4.2.6`; `4.2.6.A` ve
`4.2.6.B` **zaten top-k'da** olduğu için `graph_rag.py` onları tekrar eklemedi.

> **Atalarla:** "Çocuklarda rapor, çocuk endokrinolojisi ve metabolizma hastalıkları
> uzman hekimi … (4.2.6.B). Erişkinlerde ise erişkin endokrinoloji uzman hekimi …
> (4.2.6.A-2)."

> **Atasız:** "…rapor **erişkin endokrinoloji uzman hekiminin yer aldığı sağlık kurulu**
> tarafından düzenlenmelidir. Bu rapor, hastanın yaş grubuna ve fiziki boy uzunluğuna
> göre hazırlanır ve **en fazla 1 yıl süreyle geçerlidir**."

**Bu, README'nin eski iddiasını doğrudan çürütüyor.** Eski metin "en fazla 1 yıl
geçerli" hükmünün ancak graf genişletmesiyle bağlama girdiğini söylüyordu. Gerçekte:
(a) `4.2.6.A` doğrudan top-1 chunk; (b) atalar tamamen kapatıldığında model o hükmü
yine söylüyor — hatta **yalnızca atasız koşuda** söylüyor; (c) düz RAG de aynı bilgiyi
getiriyor (`duz-848` şu cümleyle bitiyor: "Bu rapor en fazla 1 yıl süreyle geçerli
olacaktır.").

### A3 — "Çocuk hastalarda Kronik Hepatit C'nin yeniden tedavisi nasıl yapılır?"

Bağlam 4266 → 2220 karakter (GRAF_EKLENTISI 2141 → 95). Ata `4.2.13.3.2` başlığı
"Kronik Hepatit C tedavisinde **genel hükümler**" — yani grafın en avantajlı olmasını
beklediğimiz desen: özel hüküm alt maddede, genel hüküm üst maddede.

> **Atalarla:** "…3 ila 18 yaş arası Kronik Hepatit C çocuk hastaları, tedavi almamış
> hastalarla aynı kurallara tabi olarak yeniden tedaviye alınabilirler. … tedavi 12
> haftalık doza tamamlanır. **Dayandığı madde numaraları:** 4.2.13.3.2.B.1 (1)"

> **Atasız:** "…İnterferon+Ribavirin veya Peginterferon+Ribavirin tedavisi almış ve
> komplikasyon nedeniyle tedaviye 12. haftadan önce son verilmiş olan 3-18 yaş çocuk
> hastalar yeniden tedaviye alınabilir. … tedavi 12 haftalık doza tamamlanır.
> **(Madde 4.2.13.3.2.B.1 (1))**"

**Cevap pratik olarak birebir aynı.** Ata metni bağlamın yarısını kapladığı hâlde
cevaba hiçbir hüküm eklemedi.

### Ablasyonun sonucu (negatif bulgu)

Test edilen **üç soruda da ata genişletmesi cevabın özünü değiştirmedi.** GRAF_EKLENTISI
+276%'ya çıktığında bile (A1) etki, cevabın içeriğinde değil **atıf kalitesinde** kaldı:
ata bloğu madde başlığını bağlama geri getirdiği için model çıplak fıkra numarası yerine
tam madde numarası yazabildi.

Bunun mekanik nedeni görülebilir: `graph_rag.py` çekirdekte zaten bulunan atayı tekrar
eklemiyor, ve vektör araması derin bir alt maddeyi bulduğunda üst maddesini de sıklıkla
top-k'ya sokuyor (Q2: `4.2.6.A` hem top-1 hem ata; A3: `4.2.13.3.2.B` hem top-2 hem ata).
Ata genişletmesi gerçekten yeni metin eklediğinde de (A1, A3) bu metin çoğunlukla üst
başlığın *çerçeve* cümleleri oluyor — cevabı taşıyan hüküm değil.

**Bu bir negatif sonuçtur ve olduğu gibi bırakılmıştır.** Bu korpusta, bu `k=5` ve bu
`BAGLAM_TAVANI=6000` ayarında ata genişletmesinin ölçülebilir faydası atıf
doğruluğuyla sınırlıdır. GraphRAG'in bu koşuda ispatlanan gerçek kazancı ata
genişletmesi değil, **`chunk.madde_no` üzerinden gelen yapısal kimliktir.**

## 4. Arşiv — extractive koşusu (yalnızca etiketlemeyi ölçer)

> **Uyarı:** Bu bölüm `--generator` verilmeden, yani varsayılan `extractive` üreticiyle
> alınmıştır. `ExtractiveUretici` `baglam.metin`'e bakmadığı için bu çıktılar **grafın
> ata/kardeş katkısını içermez**; yalnızca top-k retrieval ve `madde_no` etiketlemesini
> karşılaştırır. Aşağıdaki "kazanan" tablosu bu dar anlamda okunmalıdır — GraphRAG'in
> bütünsel değerlendirmesi için §1–§3'e bakın.
>
> Chunk kimlikleri hâlâ geçerlidir: düz chunk'lama düzeltmesi (1871 → 1771) yalnızca
> metnin **sonundaki** dejenere chunk'ları (`duz-1771`…`duz-1870`) kaldırdı; `duz-0`
> ile `duz-1770` arası kimlikler ve içerikleri değişmedi.

#### Komut

```bash
uv run sut compare "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?"
```

(`--generator` verilmedi, varsayılan `extractive` kullanıldı; `--k` verilmedi, varsayılan `5` kullanıldı.)

#### Çıktı

```
======================================================================
MOD: duz
======================================================================
Soru: Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?

Getirilen 5 parça:

[1] duz-848  (skor 0.90)
uyarı testi (kontrendikasyon yoksa
insülin tolerans testi tercih edilmelidir) tanı için yeterlidir.
(4) İnsülin tolerans testine göre büyüme hormonu eksikliği tanısı için pik büyüme hormonu
cevabının 3mcg/L'den küçük olduğunun raporda belirtilmesi gereklidir.
(5) Büyüme hormonu, büyüme hormonu tedavisine karar verilen hastalara erişkin
endokrinoloji uzman hekiminin yer aldığı sağlık kurulu raporuna dayanılarak erişkin endokrinoloji
veya iç hastalıkları uzman hekimleri tarafından reçete edildiğinde bedeli ödenecektir. Rapora
tedavi şeması ile ilgili ayrıntılı bilgi yazılacaktır. Bu rapor en fazla 1 yıl süreyle geçerli olacaktır.

[2] duz-838  (skor 0.89)
aşmamak üzere yapılabilir.
(3) (Ek:RG-30/8/2014-29104)(21) Bu endikasyonlar dışında bedeli ödenmez.
4.2.6 - Büyüme bozuklukları
4.2.6.A - Büyüme hormonu bozuklukları
(1) Hastanın yaş grubuna göre endokrinoloji uzman hekiminin yer aldığı sağlık kurulu
raporu ile bu hekimlerce reçete edilmesi halinde bedeli ödenir. Bu raporda, ilacın kullanım dozu,
uygulama planı ve süresi de belirtilir. Rapor, en fazla 1 yıl sü reyle geçerli olup hastanın yaşı ve
fiziki boy uzunluğu bu rapora yazılacaktır.
(2) İlaçların günlük doz miktarı belirtilmek suretiyle en fazla üçer aylık dozlar halinde
reçete edilebilir.

[3] duz-857  (skor 0.88)
ödenir. Bu raporda, ilacın
kullanım dozu, uygulama planı, süresi ve başlama kriterleri belirtilir.
4.2.6.B-1 - Başlama kriterleri
(1) İlgili uzman hekim tarafından en az 6 ay süreyle büyüme hızı izlendikten sonra
büyümeyi etkileyen sistemik bir hastalığı veya beslenme bozukluğu olmadığı tespit edilen
hastalarda; boy (-3) standart sapmanın altında, yıllık büyüme hızı yaş ve cinse göre 25 persentilin
altında, serum IGF-I düzeyi < -2 SD, serum IGFBP -3 düzeyi < -1 SD, bazal veya uyarılmış büyüme
hormonu düzeyi > 10 mcg/L, somatomedin jenerasyon testinde büyüme hormonu uyarısına IGF-I
artışının yetersiz olduğu durumlarda tedaviye başlanılır.
(2) Başlangıç dozu 120 mcg/kg/gün'e kadar çıkılabilir.
(3) Büyüme hormonu tedavisinin yerine kullanılmaz.

[4] duz-851  (skor 0.88)
olması), kontrol edilemeyen diyabet,
tedavi edilemeyen obstrüktif uyku apnesi, aktif kanser, aktif psikozu olmaması.
(2) Üçüncü basamak hastanelerde en az bir çocuk endokrinoloji uzman hekiminin yer
aldığı 3 ay süreli sağlık kurulu raporu ile çocuk endokrinoloji uz man hekimince reçete edilmesi
halinde büyüme hormonu bedelleri Kurumca karşılanır.   Tedavinin devamında raporlar 6 ay
süreli düzenlenir.
(3) Büyüme hormonu infant ve çocuklarda 0,5 mg/m²/gün dozunda başlanır. Klinik cevaba
göre ve serum IGF1 düzeyi fizyolo jik düzeylerde kalmak şartıyla 3 -6 ayda bir 1 mg/ m²/gün
dozuna geçilebilir.
(4) Serum IGF1 düzeyi +2 SD üzerine çıktığında tedaviye ara verilir.   Serum IGF1 düzeyi +2
SD altına düştüğünde tedaviye yukarıdaki koşullarda yeniden başlanabilir.

[5] duz-854  (skor 0.87)
boyun yaş ve cinsiyete göre 3
persentilin altında ( -2 SD altında) ve yıllık büyüme hızının 25 persentilin altında olması halinde
büyüme hormonu tedavisine başlanabilir.
(2) Epifiz hatları kapalı olanlara, persistan ağır sekonder hiper paratiroidizmi olanlara
(Paratiroid hormonun 500 pikogram(pg)/ml ve üzerinde olması), proliferatif veya şiddetli
nonproliferatif diyabetik retinopatisi olanlara, renal transplantasyonun ilk 1 yıl içerisindeki
hastalara veya aktif kanserlilere tedavi başlanmaz.
(3) Tedavi dozu 0,045-0,05 mg/kg/gündür.
(4) Üçüncü basamak hastanelerde en az bir çocuk nefroloji ve çocuk endokrinoloji uzman
hekiminin yer aldığı 6 ay süreli sağlık kurulu raporu ile çocuk endokrinoloji uzman hekimince
reçete edilir.

Bulunan maddeler: (madde bilgisi yok)

======================================================================
MOD: graph
======================================================================
Soru: Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?

Getirilen 5 parça:

[1] 4.2.6.A  (skor 0.95)
4.2.6.A - Büyüme hormonu bozuklukları
(1) Hastanın yaş grubuna göre endokrinoloji uzman hekiminin yer aldığı sağlık kurulu
raporu ile bu hekimlerce reçete edilmesi halinde bedeli ödenir. Bu raporda, ilacın kullanım dozu,
uygulama planı ve süresi de belirtilir. Rapor, en fazla 1 yıl sü reyle geçerli olup hastanın yaşı ve
fiziki boy uzunluğu bu rapora yazılacaktır.
(2) İlaçların günlük doz miktarı belirtilmek suretiyle en fazla üçer aylık dozlar halinde
reçete edilebilir.

[2] 4.2.6.A-2  (skor 0.95)
4.2.6.A-2 - Erişkinlerde somatropin kullanım ilkeleri; (Değişik başlık:RG-9/5/2024-32541
(5) Büyüme hormonu, büyüme hormonu tedavisine karar verilen hastalara erişkin
endokrinoloji uzman hekiminin yer aldığı sağlık kurulu raporuna dayanılarak erişkin endokrinoloji
veya iç hastalıkları uzman hekimleri tarafından reçete edildiğinde bedeli ödenecektir. Rapora
tedavi şeması ile ilgili ayrıntılı bilgi yazılacaktır. Bu rapor en fazla 1 yıl süreyle geçerli olacaktır.

[3] 4.2.6.B-1  (skor 0.93)
4.2.6.B-1 - Başlama kriterleri
(1) İlgili uzman hekim tarafından en az 6 ay süreyle büyüme hızı izlendikten sonra
büyümeyi etkileyen sistemik bir hastalığı veya beslenme bozukluğu olmadığı tespit edilen
hastalarda; boy (-3) standart sapmanın altında, yıllık büyüme hızı yaş ve cinse göre 25 persentilin
altında, serum IGF-I düzeyi < -2 SD, serum IGFBP -3 düzeyi < -1 SD, bazal veya uyarılmış büyüme
hormonu düzeyi > 10 mcg/L, somatomedin jenerasyon testinde büyüme hormonu uyarısına IGF-I
artışının yetersiz olduğu durumlarda tedaviye başlanılır.
(2) Başlangıç dozu 120 mcg/kg/gün'e kadar çıkılabilir.
(3) Büyüme hormonu tedavisinin yerine kullanılmaz.

[4] 4.2.6.A-1  (skor 0.93)
4.2.6.A-1 - Çocuklarda somatropin ve somatrogon kullanım ilkeleri;  (Değişik başlık:RG -
(2) Büyüme hormonu ile tedavisine başlanmış hastalarda epifiz hatlarının açık olması
tedavinin devamı için yeterli olu p kemik yaşı geriliği şartı aranmaz. Bu hususlar yeni
düzenlenecek 1 yıl süreli sağlık kurulu raporunda belirtilir.

[5] 4.2.6.B-2  (skor 0.93)
4.2.6.B-2 - Devam kriterleri
(1) Tedavi alan hastalar en az 3 aylık sürelerle izlenerek, radyolojik olarak epifi z hatlarının
açık olduğunun reçetede belirtilmesi kaydıyla hedeflenen yaş grubu ortalama boy skalasına göre
25 persentile ulaşana kadar, tedavi ile yıllık büyüme hızının izlemde tedavi öncesi yıllık büyüme
hızının 2 cm üstünde olan hastalarda yılda bir sağ lık kurulu raporu yenilenerek tedavi devam
ettirilir.
(2) Yenilenen raporlarda tedavi öncesi ve tedaviyle sağlanan büyüme hızı, ulaştığı boy
skalası ve epifiz hatlarının durumu belirtilir.

Bulunan maddeler: ['4.2.6.A', '4.2.6.A-2', '4.2.6.B-1', '4.2.6.A-1', '4.2.6.B-2']
Graftan eklenen atalar: ['4.2', '4.2.6', '4.2.6.A', '4.2.6.B']
```

#### Gözlem

- **Düz RAG**: Chroma üzerinde metin benzerliğiyle en iyi 5 chunk'ı buluyor, ama chunk'lar madde numarasına bağlı değil (Task 9'daki düz chunklama kimlik korumadığı için) — bu yüzden `Bulunan maddeler: (madde bilgisi yok)`. Getirilen parçalar konuyla ilgili olsa da hangi madde/alt maddeye ait olduğu çıktıdan görünmüyor.
- **Graf RAG**: Aynı vektör araması Neo4j'deki `Chunk` düğümlerinde çalışıyor; her chunk kendi `madde_no`'sunu taşıdığı için `Bulunan maddeler` listesi doğrudan görünüyor (`4.2.6.A`, `4.2.6.A-2`, `4.2.6.B-1`, `4.2.6.A-1`, `4.2.6.B-2`). Ayrıca graf, bulunan maddelerin atalarını (`4.2`, `4.2.6`, `4.2.6.A`, `4.2.6.B`) otomatik olarak bağlama ekliyor — bu ata zinciri düz RAG'da hiç yok. Örneğin `4.2.6.A-1` (çocuklarda somatropin kullanım ilkeleri) bulunduğunda, üst maddesi `4.2.6.A` (Büyüme hormonu bozuklukları, genel rapor kuralı) ve `4.2.6` (Büyüme bozuklukları, üst başlık) da bağlama dahil ediliyor; böylece cevap yalnızca alt maddedeki ayrıntıya değil, genel rapor kuralına da erişebiliyor.

---

#### Laron sendromunda mecasermin tedavisi ne zaman sonlandırılır?

```
======================================================================
MOD: duz
======================================================================
Soru: Laron sendromunda mecasermin tedavisi ne zaman sonlandırılır?

Getirilen 5 parça:

[1] duz-856  (skor 0.89)
4.2.6.B - Laron Sendromu tanı kriterleri ve rhIGF-I (mecasermin) kullanım ilkeleri
(1) En az bir (Ek ibare:RG-9/9/2017-30175)(96) çocuk endokrinolojisi ve metabolizma
hastalıkları veya çocuk endokrinoloji uzman hekiminin yer aldığı sağlık kurulu raporu ile ...
reçete edilmesi halinde bedeli ödenir. Bu raporda, ilacın kullanım dozu, uygulama planı, süresi
ve başlama kriterleri belirtilir.

[2] duz-1027  (skor 0.84)  -- lenalidomid / MDS tedavisi sonlandırma kriteri (alakasız ilaç)
[3] duz-1143  (skor 0.84)  -- NMOSB / miyastenia gravis / venetoklaks (alakasız)
[4] duz-1574  (skor 0.83)  -- 3,4 diaminopyridin / LEMS (alakasız)
[5] duz-1529  (skor 0.83)  -- spinal musküler atrofi tedavi kriterleri (alakasız)

Bulunan maddeler: (madde bilgisi yok)

======================================================================
MOD: graph
======================================================================
Soru: Laron sendromunda mecasermin tedavisi ne zaman sonlandırılır?

Getirilen 5 parça:

[1] 4.2.6.B  (skor 0.93) -- doğru madde, ama getirilen gövde sonlandırma kriterini içermiyor
[2] 4.2.14.C (skor 0.92) -- "Özel düzenleme yapılan ilaçlar" (161K karakterlik dev madde, alakasız)
[3] 4.2.14.C (skor 0.92) -- aynı dev maddenin başka bir parçası (alakasız)
[4] 4.2.14.C (skor 0.92) -- aynı dev maddenin üçüncü parçası (alakasız)
[5] 4.2.10.A-1 (skor 0.91) -- Gaucher hastalığı enzim tedavisi (alakasız)

Bulunan maddeler: ['4.2.6.B', '4.2.14.C', '4.2.14.C', '4.2.14.C', '4.2.10.A-1']
Graftan eklenen atalar: ['4.2', '4.2.10', '4.2.10.A', '4.2.14', '4.2.6']
```

**Gözlem — bu soruda GraphRAG daha kötü performans gösterdi:**

- Her iki pipeline de doğru maddeyi (`4.2.6.B`) ilk sırada buldu, ama ikisi de "ne zaman sonlandırılır" sorusuna cevap veren asıl fıkrayı (madde metninin girişindeki sonlandırma cümlesi, `duz-856` parçasının başında görünen "...azalma durumunda tedavi sonlandırılır") tam ortalayamadı.
- Düz RAG'ın 2-5 arası parçaları farklı ilaçlar/hastalıklar hakkında (lenalidomid, NMOSB, LEMS, SMA) — hepsi alakasız ama en azından birbirinden bağımsız, çeşitli.
- GraphRAG'ın 2-4 arası parçaları ise **aynı dev maddenin** (`4.2.14.C`, bilinen sınır: 161.000 karakter, 77 parçaya bölünmüş) üç ayrı chunk'ı. Bu madde o kadar çok chunk'a bölünmüş ki, gömme uzayında yoğun bir küme oluşturuyor ve alakasız olsa bile skor sıralamasında üst sıralara sızıyor. Sonuç: bağlam penceresinin %60'ı tek (ve yanlış) bir maddeyle dolduruluyor — bu, GraphRAG'ın ata-genişletmesinden bağımsız, madde-boyu chunk'lamanın kendi zaafı.
- Bu, brief'te sorulan "düz RAG'in eşit ya da daha iyi olduğu" örneklerden biri: burada GraphRAG'in çeşitliliği düz RAG'e göre daha düşük, çünkü aşırı büyük tek bir maddenin chunk'ları birbirini pekiştirerek yanlış sinyali güçlendiriyor.

---

#### IVF tedavisinde kayıtların tutulması kimin sorumluluğundadır?

```
======================================================================
MOD: duz
======================================================================
Soru: IVF tedavisinde kayıtların tutulması kimin sorumluluğundadır?

Getirilen 5 parça:

[1] duz-338  (skor 0.89)
2.4.4.İ.1-4 - Kayıtların tutulması
(1) Kurumla sözleşmeli ... üremeye yardımcı tedavi merkezlerinde, IVF kapsamında yapılan
her türlü tıbbi işlemin kaydının tutulması ve tutulan kayıtların denetim esnasında ibrazı
zorunludur. Bu kayıtların doğru ve sağlıklı bir şekilde tutulması ve muhafazasında, merkez
sorumlusu ve ruhsat (uygunluk belgesi) sahibi kişiler, müşterek ve müteselsilen yükümlüdür.

[2] duz-335  (skor 0.86) -- 2.4.4.İ-1-3, IVF bedellerinin ödenmesi (komşu madde, ilgili)
[3] duz-325  (skor 0.85) -- 2.4.4.İ-1 kapsamındaki yaş şartı (ilgili)
[4] duz-340  (skor 0.85) -- 2.4.4.İ-1 preimplantasyon genetik tanı istisnası (ilgili)
[5] duz-326  (skor 0.85) -- 2.4.4.İ-1 devam maddeleri (ilgili)

Bulunan maddeler: (madde bilgisi yok)

======================================================================
MOD: graph
======================================================================
Soru: IVF tedavisinde kayıtların tutulması kimin sorumluluğundadır?

Getirilen 5 parça:

[1] 2.4.4.İ-1-4  (skor 0.95)
2.4.4.İ-1-4 - Kayıtların tutulması
(1) ... Bu kayıtların doğru ve sağlıklı bir şekilde tutulması ve muhafazasında, merkez
sorumlusu ve ruhsat (uygunluk belgesi) sahibi kişiler, müşterek ve müteselsilen yükümlüdür.

[2] 2.4.4.İ-1-2  (skor 0.92) -- IVF sağlık kurulu raporu
[3] 2.4.4.İ-1    (skor 0.92) -- İnvitro fertilizasyon (IVF), yaş şartı
[4] 2.4.4.İ-1-2  (skor 0.92) -- IVF sağlık kurulu raporu (başka fıkra)
[5] 2.4.4.İ-1-2  (skor 0.92) -- IVF sağlık kurulu raporu (başka fıkra)

Bulunan maddeler: ['2.4.4.İ-1-4', '2.4.4.İ-1-2', '2.4.4.İ-1', '2.4.4.İ-1-2', '2.4.4.İ-1-2']
Graftan eklenen atalar: ['2.4.4', '2.4.4.İ', '2.4.4.İ-1']
```

**Gözlem — bu soruda iki pipeline de aynı doğru içeriği buluyor, sonuç fiilen berabere:**

- Her iki pipeline de doğru paragrafı (madde: `2.4.4.İ-1-4`, "Kayıtların tutulması") ilk sırada, neredeyse aynı metinle getirdi. Cevap değişmiyor.
- Fark yalnızca kaynak gösterilebilirlikte: düz RAG `duz-338` diyor, GraphRAG `2.4.4.İ-1-4` diyor. Bu madde numarası, tam olarak Task 14 brief'inde bahsi geçen **1 otomatik düzeltmenin** (`2.4.4.İ.1-4` → `2.4.4.İ-1-4`, resmi belgedeki yazım hatası) konusu olan maddedir — parça metninin içinde ham hali (`2.4.4.İ.1-4`) hâlâ görünüyor ama düzeltilmiş numara (`2.4.4.İ-1-4`) graf düğümünün kimliği olarak kullanılıyor.
- GraphRAG'in 2-5 arası parçalarının hepsi aynı `2.4.4.İ-1` alt ağacından (raporlama, süre) — düz RAG'in 2-5 arası parçaları da aynı maddelerden ama farklı sırada. İçerik kapsamı pratikte örtüşüyor; burada GraphRAG'in tek gerçek katkısı doğru madde numarasını isimlendirebilmesi.

---

#### Diyaliz tedavilerinde hangi sağlık hizmeti sunucuları yetkilidir?

```
======================================================================
MOD: duz
======================================================================
Soru: Diyaliz tedavilerinde hangi sağlık hizmeti sunucuları yetkilidir?

Getirilen 5 parça:

[1] duz-23  (skor 0.87)  -- kronik hemodiyaliz sevk kuralları (dolaylı, "hangi sunucu" değil "nasıl sevk")
[2] duz-109 (skor 0.86)  -- ağız diş sağlığı hizmet alımı (alakasız)
[3] duz-107 (skor 0.86)  -- sözleşmeli sağlık hizmeti sunucuları genel hükmü (dolaylı)
[4] duz-3   (skor 0.86)  -- 1.4.1.B / 1.4.2.A basamak tanımları (kısmen ilgili, madde başlıkları karışık)
[5] duz-16  (skor 0.86)  -- radyoterapi ve hemodiyaliz sevk kuralları (dolaylı)

Bulunan maddeler: (madde bilgisi yok)

======================================================================
MOD: graph
======================================================================
Soru: Diyaliz tedavilerinde hangi sağlık hizmeti sunucuları yetkilidir?

Getirilen 5 parça:

[1] 1.4.2.A  (skor 0.93)
1.4.2.A - İkinci basamak resmi sağlık hizmeti sunucuları
... 6) Kamu kurumlarına ait diyaliz merkezleri, üremeye yardımcı tedavi merkezleri,
hiperbarik oksijen tedavi merkezleri, tıbbi laboratuvarlar gibi müstakil olarak ruhsatlandırılan
tanı ve tedavi merkezleri.

[2] 1.4.1.A  (skor 0.93) -- birinci basamak resmi sağlık hizmeti sunucuları
[3] 2.2      (skor 0.93) -- sözleşmeli sağlık hizmeti sunucuları genel hükmü
[4] 1.4.2.B  (skor 0.93) -- ikinci basamak özel sağlık hizmeti sunucuları, "Özel Diyaliz merkezleri"
[5] 1.4.1.B  (skor 0.92) -- birinci basamak özel sağlık hizmeti sunucuları

Bulunan maddeler: ['1.4.2.A', '1.4.1.A', '2.2', '1.4.2.B', '1.4.1.B']
Graftan eklenen atalar: ['1.4', '1.4.1', '1.4.2']
```

**Gözlem — bu soruda GraphRAG net biçimde kazandı:**

- GraphRAG doğrudan "hangi sağlık hizmeti sunucuları" sorusuna yapısal cevap veren maddeleri (`1.4.2.A`, `1.4.2.B` — "diyaliz merkezleri" ifadesi metinde geçiyor) ilk sıralara getirdi.
- Düz RAG ise soruyla yüzeysel olarak örtüşen ama asıl soruya (yetkili sunucu tipleri listesi) değil, sevk prosedürüne odaklanan parçalar getirdi (`duz-23`, `duz-16`) — cevap "kim yetkili" değil "nasıl sevk edilir" oldu.
- Buradaki fark ata-genişlemesinden değil, doğrudan chunk düzeyinde madde kimliğinin korunmasından kaynaklanıyor: `1.4.2.A` maddesinin tamamı tek bir madde-chunk'ı olarak bütün kaldığı için "diyaliz merkezleri" ifadesi geçen liste maddesi net biçimde öne çıktı. Düz RAG'de aynı liste muhtemelen cümle sınırlı chunk'lara bölünmüş ve arama sinyali seyrelmiş.

---

#### Epidural girişimler hangi maddede düzenlenmiştir?

```
======================================================================
MOD: duz
======================================================================
Soru: Epidural girişimler hangi maddede düzenlenmiştir?

Getirilen 5 parça:

[1] duz-354  (skor 0.85)
2.4.4.L – Epidural Girişimler (Ek:RG-25/3/2017-30018)(84)
(1) P551120, P615895 ve P615991 kodlu işlemler sadece SUT EK-2/C Listesinde belirtilen
puanlar üzerinden faturalandırılacaktır. ...

[2] duz-355  (skor 0.83) -- 2.4.4.L'nin devamı (doğru madde, 2. fıkra)
[3] duz-253  (skor 0.82) -- APD/hemodiyaliz + 2.4.4.E invaziv kardiyolojik girişimler (alakasız)
[4] duz-88   (skor 0.81) -- istisnai sağlık hizmetleri listesi (alakasız)
[5] duz-323  (skor 0.81) -- 2.4.4.İ yardımcı üreme yöntemi (alakasız)

Bulunan maddeler: (madde bilgisi yok)

======================================================================
MOD: graph
======================================================================
Soru: Epidural girişimler hangi maddede düzenlenmiştir?

Getirilen 5 parça:

[1] 2.4.4.L  (skor 0.93) -- 2. fıkra (Transsakral girişim kriterleri)
[2] 2.4.4.L  (skor 0.93) -- 1. fıkra (faturalandırma/branş kriterleri)
[3] 2.4.4.L  (skor 0.92) -- 3. fıkra (lomber vaka kriterleri)
[4] 3.3.4.A  (skor 0.90) -- kemik grefti epikriz kaydı (yalnızca "epikriz" kelime benzerliği, alakasız)
[5] 2.1.2.B  (skor 0.90) -- günübirlik tedavi kapsamı (bölgesel/lokal anestezi geçiyor, dolaylı)

Bulunan maddeler: ['2.4.4.L', '2.4.4.L', '2.4.4.L', '3.3.4.A', '2.1.2.B']
Graftan eklenen atalar: ['2.1', '2.1.2', '2.4', '2.4.4', '3.3', '3.3.4']
```

**Gözlem — bu soruda GraphRAG biraz daha iyi:**

- Doğru madde (`2.4.4.L`) her iki pipeline'da da 1. sırada, ama GraphRAG doğru maddenin **3 fıkrasının tamamını** ilk 3 sırada getirdi; düz RAG yalnızca 2 fıkrasını getirebildi (kalan 3 slot alakasız içerikle doldu).
- Soru "hangi maddede düzenlenmiştir" olduğu için asıl beklenen cevap tek bir madde numarası (`2.4.4.L`) — bu, GraphRAG'in `Bulunan maddeler` listesinden doğrudan okunabilirken, düz RAG çıktısında bu bilgi metnin içine gömülü, ayrı bir alan olarak yok.
- Kalan 2 slotta GraphRAG da ("3.3.4.A" epikriz, "2.1.2.B" günübirlik tedavi) tam alakasız/dolaylı içerik getirdi — burada da ata-genişlemesi sinyali güçlendirmiyor, sadece embedding benzerliği (kelime örtüşmesi: "epikriz", "bölgesel/lokal anestezi") kaynaklı gürültü var.

---

#### Beş sorunun özet karşılaştırması

| # | Soru | Kazanan | Not |
|---|------|---------|-----|
| 1 | Büyüme hormonu raporu | GraphRAG | Ata zinciri (`4.2.6.A-1 ← 4.2.6.A ← 4.2.6`) cevaba genel rapor kuralını da ekliyor |
| 2 | Laron/mecasermin sonlandırma | **Düz RAG** (kısmen) | GraphRAG'in üst sıraları dev `4.2.14.C` maddesinin (161K karakter, 77 parça) tekrarlayan chunk'larıyla dolduruldu — çeşitlilik düz RAG'de daha iyi |
| 3 | IVF kayıt sorumluluğu | Berabere | İçerik aynı; tek fark kaynak numarası (`duz-338` vs `2.4.4.İ-1-4`) |
| 4 | Diyaliz yetkili sunucular | GraphRAG | Madde-bütünlüğü korunduğu için liste maddeleri (`1.4.2.A`, `1.4.2.B`) net geldi |
| 5 | Epidural hangi madde | GraphRAG (hafif) | Doğru maddenin 3/3 fıkrası bulundu (düz RAG 2/3), madde numarası doğrudan cevaplanabiliyor |

Sonuç: 5 sorunun 3'ünde GraphRAG üstün, 1'inde berabere, 1'inde (Laron/mecasermin) GraphRAG'in madde-boyu chunk'lama stratejisi dev bir maddenin (`4.2.14.C`) chunk'larının aşırı temsiliyle kendi ayağına dolanıyor. Bu, "GraphRAG her zaman kazanır" iddiasının gerçek veriyle doğrulanmadığını gösteriyor.
