# Karşılaştırma Örnekleri: Düz RAG vs Graf RAG

Bu dosya `sut compare` komutunun uçtan uca çıktısını belgeler. Task 14'te kullanılacaktır.

## Komut

```bash
uv run sut compare "Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?"
```

(`--generator` verilmedi, varsayılan `extractive` kullanıldı; `--k` verilmedi, varsayılan `5` kullanıldı.)

## Çıktı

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

## Gözlem

- **Düz RAG**: Chroma üzerinde metin benzerliğiyle en iyi 5 chunk'ı buluyor, ama chunk'lar madde numarasına bağlı değil (Task 9'daki düz chunklama kimlik korumadığı için) — bu yüzden `Bulunan maddeler: (madde bilgisi yok)`. Getirilen parçalar konuyla ilgili olsa da hangi madde/alt maddeye ait olduğu çıktıdan görünmüyor.
- **Graf RAG**: Aynı vektör araması Neo4j'deki `Chunk` düğümlerinde çalışıyor; her chunk kendi `madde_no`'sunu taşıdığı için `Bulunan maddeler` listesi doğrudan görünüyor (`4.2.6.A`, `4.2.6.A-2`, `4.2.6.B-1`, `4.2.6.A-1`, `4.2.6.B-2`). Ayrıca graf, bulunan maddelerin atalarını (`4.2`, `4.2.6`, `4.2.6.A`, `4.2.6.B`) otomatik olarak bağlama ekliyor — bu ata zinciri düz RAG'da hiç yok. Örneğin `4.2.6.A-1` (çocuklarda somatropin kullanım ilkeleri) bulunduğunda, üst maddesi `4.2.6.A` (Büyüme hormonu bozuklukları, genel rapor kuralı) ve `4.2.6` (Büyüme bozuklukları, üst başlık) da bağlama dahil ediliyor; böylece cevap yalnızca alt maddedeki ayrıntıya değil, genel rapor kuralına da erişebiliyor.

---

## Laron sendromunda mecasermin tedavisi ne zaman sonlandırılır?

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

## IVF tedavisinde kayıtların tutulması kimin sorumluluğundadır?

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

## Diyaliz tedavilerinde hangi sağlık hizmeti sunucuları yetkilidir?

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

## Epidural girişimler hangi maddede düzenlenmiştir?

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

## Beş sorunun özet karşılaştırması

| # | Soru | Kazanan | Not |
|---|------|---------|-----|
| 1 | Büyüme hormonu raporu | GraphRAG | Ata zinciri (`4.2.6.A-1 ← 4.2.6.A ← 4.2.6`) cevaba genel rapor kuralını da ekliyor |
| 2 | Laron/mecasermin sonlandırma | **Düz RAG** (kısmen) | GraphRAG'in üst sıraları dev `4.2.14.C` maddesinin (161K karakter, 77 parça) tekrarlayan chunk'larıyla dolduruldu — çeşitlilik düz RAG'de daha iyi |
| 3 | IVF kayıt sorumluluğu | Berabere | İçerik aynı; tek fark kaynak numarası (`duz-338` vs `2.4.4.İ-1-4`) |
| 4 | Diyaliz yetkili sunucular | GraphRAG | Madde-bütünlüğü korunduğu için liste maddeleri (`1.4.2.A`, `1.4.2.B`) net geldi |
| 5 | Epidural hangi madde | GraphRAG (hafif) | Doğru maddenin 3/3 fıkrası bulundu (düz RAG 2/3), madde numarası doğrudan cevaplanabiliyor |

Sonuç: 5 sorunun 3'ünde GraphRAG üstün, 1'inde berabere, 1'inde (Laron/mecasermin) GraphRAG'in madde-boyu chunk'lama stratejisi dev bir maddenin (`4.2.14.C`) chunk'larının aşırı temsiliyle kendi ayağına dolanıyor. Bu, "GraphRAG her zaman kazanır" iddiasının gerçek veriyle doğrulanmadığını gösteriyor.
