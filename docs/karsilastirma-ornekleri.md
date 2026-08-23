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
