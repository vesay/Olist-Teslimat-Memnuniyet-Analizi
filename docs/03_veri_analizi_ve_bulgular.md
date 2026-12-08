# 03 · Veri Analizi ve Bulgular

> Analiz penceresi **01.01.2017 – 22.08.2018** (20 ay, 98.577 sipariş). Teslimat metrikleri **95.530 geçerli teslimat** üzerinden hesaplanır (teslim edildi + teslim tarihi dolu + zaman sırası tutarlı).
> Her bulgunun yanında, rakamı üreten SQL dosyası ya da betik yazılıdır. Rakamlar `python run_all.py` ile yeniden üretilir; `tests/` README ve bu dokümandaki kilit rakamların çıktılarla aynı olduğunu doğrular.

## 1. Veriye güven: Veri kalitesi skor kartı

Olist verisi gerçek bir pazaryerinden geldiği için temiz değildir. Analizden önce 13 kural çalıştırıldı. Hiçbir satır silinmedi; sorunlu kayıtlar işaretlendi ve analizler bu işaretlere göre filtrelendi.

| Kural | Tablo | Kontrol | Sorunlu kayıt | Alınan aksiyon |
|---|---|---|---:|---|
| DQ-01 | orders | `order_id` tekil | 0 | — |
| DQ-02 | orders → customers | Her siparişin müşterisi var (FK) | 0 | — |
| DQ-03 | order_items | Sipariş, ürün ve satıcı mevcut (FK) | 0 | — |
| DQ-04 | orders | "delivered" siparişin teslim tarihi dolu | 8 | Teslimat metriklerinden hariç |
| DQ-05 | payments | Her siparişin ödeme kaydı var | 1 | Ciro kalem tutarından hesaplanır |
| DQ-06 | products | Ürün kategorisi dolu | 610 (%1,9) | Kategori = `unknown` |
| DQ-07 | products | Kategorinin İngilizce karşılığı var | 13 | Portekizce adı kullanılır |
| DQ-08 | orders | Zaman sırası: satın alma ≤ onay ≤ kargo ≤ teslim | 189 | İşaretlendi, süre analizlerinden hariç |
| DQ-09 | orders | İptal edilen siparişin teslim tarihi olmamalı | 6 | Durum esas alınır |
| DQ-10 | payments ↔ items | Ödeme ile kalem+kargo toplamı farkı ≤ 1 BRL | 312 | Fark taksit faizi/kupon; ciro = kalem tutarı |
| DQ-11 | reviews | Sipariş başına en fazla 1 yorum | 547 sipariş | En son yanıtlanan yorum tutulur |
| DQ-12 | orders | Ay hacmi medyan ayın %10'u altındaysa ay eksik | 349 | 2016 ve Eyl–Eki 2018 pencere dışı |
| DQ-13 | orders | **Veri çekim kesintisi:** günlük hacim 28 günlük medyanın %60'ının altına düşüp toparlanmıyorsa | 515 | 23.08.2018 sonrası pencere dışı |

**DQ-13 neden önemli?** Günlük sipariş sayısı 22 Ağustos'tan sonra 250 → 144 → 99 → … → 1 diye düşüyor. Bu bir talep çöküşü değil, veri setinin hazırlanma biçiminden kaynaklanan bir kesinti. Fark edilmeseydi talep tahmini "ağustos sonunda talep çöktü" sonucuna varacak, son haftanın geç teslimat oranı da olduğundan düşük görünecekti (henüz teslim edilmemiş yavaş siparişler veride yok). Kaynak: `outputs/daily_tail_cutoff.csv`.

## 2. Bulgular

### F1. Söz verilen tarihi aşmak, memnuniyeti uçurumdan aşağı itiyor

![](../charts/01_gecikme_ve_puan.png)

| Teslimat, söz verilen tarihe göre | Sipariş payı | Kötü yorum (1–2 yıldız) | 5 yıldız |
|---|---:|---:|---:|
| 14+ gün erken | %43,6 | %9,0 | %64 |
| 7-13 gün erken | %35,5 | %8,9 | %62 |
| 1-6 gün erken | %12,8 | %10,7 | %56 |
| Tam gününde | %1,3 | %12,5 | %50 |
| 1-3 gün geç | %2,0 | **%32,2** | %33 |
| 4-7 gün geç | %1,8 | %67,6 | %14 |
| 8-14 gün geç | %1,5 | %80,2 | %7 |
| 15+ gün geç | %1,4 | %78,3 | %7 |

- Erken teslim memnuniyeti çok az artırıyor (14 gün erken: %9,0, tam gününde: %12,5). Buna karşılık **tarihi 1–3 gün aşmak kötü yorum oranını 2,6 katına çıkarıyor.**
- **Dikkat:** 4+ gün geç siparişlerde yorumların büyük çoğunluğu ürün gelmeden yazılıyor (F6). Bu satırlardaki %68–80, "ürün geç geldi" ile "ürün henüz gelmedi" durumlarını birlikte ölçer. Ayrıştırılmış etki aşağıda (T1b).
- Kaynak: `sql/analysis/03_gecikme_ve_puan.sql`

### F2. Memnuniyeti mutlak süre değil, verilen söz belirliyor

![](../charts/02_beklenti_etkisi.png)

Aynı sürede gelen siparişler karşılaştırıldığında, söz tutulmuşsa müşteri memnun, tutulmamışsa memnun değil:

| Gerçekleşen teslim süresi | Söz tutuldu: kötü yorum | Söz tutulmadı: kötü yorum |
|---|---:|---:|
| 11–15 gün | %9,3 | %35,3 |
| **16–20 gün** | **%11,1** | **%43,5** |
| 21–25 gün | %13,2 | %44,1 |

**Sağlamlık:** Tablodaki "söz tutulmadı" oranları, ürün gelmeden yazılan yorumları da içeriyor (F6). Yalnızca ürün geldikten sonra yazılan yorumlar alındığında fark küçülüyor ama kaybolmuyor: 11–15 gün %16,6, **16–20 gün %22,5**, 21–25 gün %23,1. Yani aynı sürede gelen siparişte sözün tutulmaması kötü yorumu yaklaşık **2 kat** artırıyor; tablodaki ~4 katın kalanı "ürün henüz gelmedi" etkisi.

**Sonuç:** Müşteriye verilen söz, deneyimin bir parçası. Bu bulgu iki öneriyi destekliyor: (a) riskli siparişte sözü baştan gerçekçi vermek (F7), (b) söz tutulamayacaksa müşteriyi önceden bilgilendirmek (E1 deneyi). Kaynak: `outputs/beklenti_etkisi.csv`.

**İstatistiksel doğrulama** (`scripts/04_istatistik.py`):

| Test | Sonuç |
|---|---|
| T1 Ham risk oranı | Geç teslimatta kötü yorum riski **6,75 kat** (%95 GA 6,56–6,94) |
| T2 Eyalet içinde (Mantel–Haenszel) | 6,52 kat; kategori içinde 6,69 kat; eyalet × kategori içinde **6,43 kat** |
| T3 Lojistik regresyon (eyalet, kategori, sepet tipi, fiyat, kargo payı ve ay sabit) | Odds oranı **17,0** (%95 GA 16,1–18,1); modeldeki en güçlü değişken |
| **T1b Sağlamlık: yalnızca ürün geldikten sonra yazılan yorumlar** | Risk oranı **2,72** (%95 GA 2,49–2,96); geç siparişte kötü yorum %25,1, zamanında %9,2 |

Etki uzak eyaletlerden, belirli kategorilerden ya da kriz aylarından kaynaklanmıyor. Bu değişkenler sabit tutulduğunda da büyüklüğü neredeyse aynı kalıyor.

**T1 ile T1b neden farklı?** Geç siparişlerin yorumlarının %74,5'i ürün gelmeden yazılıyor (F6). T1'deki 6,75 kat, iki ayrı mekanizmayı birlikte ölçüyor:
1. **Gecikmenin kendisi:** Ürünü geç ama eksiksiz alan müşteri bile **2,7 kat** daha sık kötü yorum veriyor (T1b). Bu, gecikmeyi önlemenin gerçek değeridir.
2. **"Ürün henüz gelmedi" anı:** Müşteri, ürünü beklerken gelen ankete kızgınlıkla yanıt veriyor. Bu kısım anket kuralı düzeltildiğinde (BR-04) ölçümden kalkar.

Bu ayrım business case için kritik: Anket kuralı diğer aksiyonlardan önce devreye girdiği için, önlenen her geç teslimatın kötü yorumu ne kadar azalttığı 6,75 katlık farkla değil, anket düzeltmesi sonrası farkla hesaplanmıştır (docs/01).

### F3. Gecikme sıçramaları kargo kaynaklı, vaat ise sabit kalıyor

![](../charts/03_aylik_gecikme_kaynagi.png)

| Dönem | Geç teslimat | Kargoda geçen süre | Satıcının kargoya verme süresi |
|---|---:|---:|---:|
| Normal aylar | %4,0 | 7,7 gün | 2,5 gün |
| Kasım 2017 (Black Friday) | %12,4 | 11,1 gün | 3,6 gün |
| Şubat–Mart 2018 | **%16,6** | **13,2 gün** | 3,1 gün |
| → Şubat–Mart 2018, Rio de Janeiro | **%34,3** | 20,7 gün | 3,1 gün |

- Satıcının hazırlık süresi kriz aylarında da yaklaşık 3 gün civarında kalıyor. Buna karşılık kargoda geçen süre normal aylara göre %70 artıyor. Darboğaz kargo kapasitesinde.
- Söz verilen süre kriz aylarında normal aylarla aynı (≈23–24 gün). **Vaat, kargo koşullarına uyum sağlamıyor.**
- 21 Mayıs 2018 haftasında sipariş hacmi yarıya düşüyor. Bu tarih Brezilya'daki kamyoncu grevinin başlangıcına denk geliyor. Grev bilgisi dış bir bilgidir ve veriden doğrulanamaz.
- Kaynak: `sql/analysis/02_aylik_trend.sql`, `06_kargo_krizi.sql`

### F4. Satıcı kargoya geç verdiğinde geç teslimat riski 3,9 katına çıkıyor

![](../charts/04_kok_neden_satici_kargo.png)

| Satıcı ürünü kargoya… | Siparişlerin payı | Geç teslimat oranı | Tüm geç teslimatlar içindeki pay |
|---|---:|---:|---:|
| son tarihten **sonra** verdi | %9,0 | **%21,1** | **%27,7** |
| zamanında verdi | %91,0 | %5,4 | %72,3 |

Geç teslimatların %27,7'sinde satıcı kargoya geç vermiş. Ama bu siparişlerin bir kısmı satıcı zamanında verseydi de geç kalacaktı (zamanında verilenlerde bile geç oranı %5,4). Satıcıya **atfedilebilir** pay bu yüzden daha küçük: %27,7 × (1 − %5,4 / %21,1) = **%20,6**, yani geç teslimatların **yaklaşık 5'te 1'i.** Bu kısım kontrol edilebilir: satıcıya SLA tanımlanabilir, uyarı gönderilebilir, yaptırım uygulanabilir. Kalan kısım ağırlıkla kargoda geçen süre ve kriz dönemleriyle ilgili (F3). Kaynak: `sql/analysis/05_gecikme_kok_neden.sql`.

### F5. Geç teslimatlar az sayıda satıcıda toplanıyor: 121 satıcı istatistiksel olarak işaretlendi

![](../charts/06_satici_pareto.png)

- **98 satıcı (%3,4)**, geç teslimatların %50'sini oluşturuyor. Bu satıcıların hacim payı %42. Geç teslimat payının hacim payından yüksek olması, sorunun yalnızca "çok satmaktan" kaynaklanmadığını gösteriyor.
- **İşaretleme kuralı:** En az 30 teslimatı olan 615 satıcı için kargoya geç veriş oranının **Wilson %95 güven aralığı** hesaplandı. Küçük satıcılar şans eseri kötü görünüp haksız yere işaretlenmesin diye nokta tahmini değil, aralığın **alt sınırı** kullanıldı.
  - **Kırmızı:** Alt sınır platform oranının (%8,9) 2 katından yüksek → **54 satıcı**
  - **Sarı:** Alt sınır platform oranından yüksek → **67 satıcı**

| Grup | Satıcı | Teslimat payı | Kargoya geç veriş oranı | Kargoya geç verişlerin payı | Geç teslimatların payı |
|---|---:|---:|---:|---:|---:|
| Kırmızı | 54 | %7,4 | %33,6 | %27,7 | %11,9 |
| Sarı | 67 | %10,2 | %17,2 | %19,6 | %13,0 |
| **İşaretli toplam** | **121** | **%17,6** | — | **%47,4** | **%24,8** |

- **Çoklu karşılaştırma uyarısı:** 615 satıcı aynı anda test edildiği için, hiçbir satıcı gerçekte platformdan kötü olmasa bile tek yönlü %2,5 hata payıyla yaklaşık **15,4** satıcı şans eseri "Sarı" çıkardı. 67 Sarı satıcının bir kısmı bu yüzden yanlış pozitif olabilir. Bu nedenle **Sarı yalnızca izleme ve destek** içindir; yaptırım yalnızca Kırmızı'ya uygulanır (KT-02). Kırmızı eşiği (alt sınır > 2 × platform oranı) yanlış pozitifi pratikte sıfırlar.
- **Pencere notu:** Bu analizde kural 20 aylık pencerenin tamamına uygulandı (geriye dönük test). Üretimde FR-03 gereği son 90 günlük kayan pencereyle çalışır; bu yüzden işaretli satıcı sayısı haftadan haftaya değişecektir.

Kaynak: `sql/analysis/09_satici_karnesi.sql`, `10_satici_pareto.sql`, `outputs/satici_bayraklari.csv`, `outputs/satici_bayrak_ozet.csv`.

### F6. Anket yanlış zamanda gönderiliyor: geç siparişlerde müşteri ürünü almadan puan veriyor

![](../charts/05_anket_zamanlamasi.png)

| | Yorum | Ürün gelmeden yazılan | Ortalama puan |
|---|---:|---:|---:|
| Geç sipariş, ürün **gelmeden** yazılan yorum | 4.746 | **%74,5** | **1,84** |
| Geç sipariş, ürün geldikten sonra yazılan yorum | 1.627 | — | 3,52 |
| Zamanında sipariş, ürün geldikten sonra yazılan yorum | 88.296 | %0,2 | 4,29 |

- Zamanında gelen siparişlerde yorum, teslimattan ortalama **1,1 gün sonra** yazılıyor. Geç siparişlerde ise söz verilen tarihten **~2,3 gün sonra** ve teslimattan ortalama **11 gün önce** yazılıyor. Yani anket teslimattan bağımsız olarak söz verilen tarihte tetikleniyor.
- Ürünü almadan yazılan yorum, ürün geldikten sonra yazılana göre **1,68 puan düşük** (T7, Welch t-testi, %95 GA 1,60–1,77).
- **Fark gecikmenin uzunluğundan mı geliyor?** Hayır. Ürün gelmeden yazılan yorumlar ortalamada daha uzun gecikmelere ait, bu yüzden T7 gecikme süresi sabit tutularak tekrarlandı (T7b): **aynı gecikme bandında da** fark sürüyor (1–3 gün geç: −1,15 puan; 4–7 gün geç: −1,52 puan; ikisinde de %95 GA sıfırı içermiyor).
- **Etkisi:** Satıcı puanları ve platformun memnuniyet ölçümü, ürün gelmeden verilen puanlarla bozuluyor. Anket teslimattan sonra gönderilseydi ölçülen ortalama puan **4,13 → 4,20** olurdu (aralık 4,17–4,23; son 12 ay, `outputs/business_case_ozet.csv`). Düzeltme, her yoruma **aynı gecikme bandında** teslimattan sonra yazılan yorumların puanını vererek hesaplandı. 8+ gün geç siparişlerde ürün geldikten sonra yazılmış yorum neredeyse hiç olmadığı için aralık bu bilinmezlikten geliyor. Bu müşteri deneyiminde bir iyileşme değil, **ölçümün düzeltilmesi.**
- Kaynak: `sql/analysis/08_anket_zamanlamasi.sql`

### F7. Teslim tarihi vaadi: "Vaadi kısaltalım" hipotezi reddedildi, "riskli siparişte uzatalım" kabul edildi

![](../charts/09_eta_odunlesim.png)

**Hipotez:** Söz verilen süre (24,3 gün) gerçekleşen sürenin (12,6 gün) iki katı. Siparişlerin %79'u en az 7 gün erken geliyor. Ödeme sayfasında daha kısa bir süre göstermek satışı artırabilir. Peki geç teslimatı artırmadan kısaltmak mümkün mü?

**Yöntem:** 2017-07 – 2018-08 arasındaki 81.604 sipariş üzerinde 8 politika karşılaştırıldı (`scripts/06_teslim_tarihi_simulasyonu.py`):
- **Basit kural:** Rota (satıcı eyaleti → müşteri eyaleti) bazında son 7 haftanın P90 / P95 teslim süresi.
- **ETA modeli:** Quantile gradient boosting, her ay yeniden eğitildi. Özellikler: rota, kargo ücreti, ağırlık, satıcı geçmişi ve son 14 günün teslimat süresi (kriz sinyali). **Veri sızıntısı yok:** Model yalnızca tahmin anından önce teslim edilmiş siparişleri görüyor.
- **Hibrit:** Mevcut vaadi koru, model daha uzun bir süre öngörüyorsa vaadi uzat.

| Politika | Ortalama vaat | Geç teslimat | Kriz aylarında geç | Tahmini kötü yorum (bugünkü anket düzeninde) |
|---|---:|---:|---:|---:|
| **Mevcut Olist vaadi** | 23,9 gün | **%7,3** | %16,6 | 10.579 |
| Kural: rota P90 | 19,0 gün | %14,0 | %21,8 | +1.912 |
| Model: P90 | 19,6 gün | %13,0 | %22,6 | +1.651 |
| Model: P95 | 23,1 gün | %8,4 | %15,7 | +368 |
| **Hibrit P85 (önerilen)** | 24,5 gün (+0,6) | **%6,5** | %15,9 | **−201** |
| Hibrit P90 | 25,0 gün (+1,1) | %6,1 | %15,1 | −319 |

**Sonuç:**
1. **Hiçbir politika vaadi kısaltıp geç teslimat oranını koruyamadı.** Olist'in vaadi ortalamaya göre uzun görünüyor, ama teslim süresi dağılımının **kuyruğu** (P95) yüzünden bu kadar uzun olması gerekiyor. Sorun ortalamada değil, **değişkenlikte.**
2. Gelişmiş ETA modeli vaadi yalnızca 0,8 gün kısalttığında bile geç teslimat %7,3'ten %8,4'e çıkıyor. Daha kısa bir vaadin satışa katkısı ölçülemedi, ama bu kadar küçük bir kısaltma için müşteri memnuniyetinden ödün vermek savunulamaz.
3. Değer, vaadi **yalnızca riskli siparişte uzatmakta:** Hibrit P85 ortalama vaadi 0,6 gün uzatıyor, geç teslimatı %11 azaltıyor (−677 sipariş) ve tahmini 201 kötü yorumu önlüyor.
4. Tablodaki kötü yorum farkları bugünkü anket düzeniyle hesaplandı. Business case'te bu kaldıraç (L2), diğerleriyle aynı biçimde "önlenen geç teslimat × anket düzeltmesi sonrası fark" ile değerlendirilir.
5. Asıl kaldıraç vaat algoritması değil, **değişkenliği azaltmak:** satıcı SLA'sı (F4–F5) ve kriz dönemi kargo kapasitesi (F3).

### F8. Çok satıcılı ve çok kalemli sepetler, zamanında gelse bile memnuniyetsiz

![](../charts/07_sepet_yapisi.png)

| Sepet tipi | Sipariş payı | Kötü yorum (yalnızca zamanında teslimatlar) |
|---|---:|---:|
| Tek kalem | %90,1 | %7,5 |
| Tek satıcı, çok kalem | %8,6 | **%21,0** |
| Birden fazla satıcı | %1,3 | **%46,8** |

- Lojistik modelde (T3) gecikme sabitken çok satıcılı sepetin odds oranı **9,9**, tek satıcılı çok kalemli sepetinki **2,8.**
- Yorum metinleri nedeni gösteriyor: Çok satıcılı sepetteki kötü yorumların **%49'u "eksik ürün / parçalı teslimat"** temalı. Ürünler ayrı paketlerde, farklı günlerde geliyor. Sistem siparişi "teslim edildi" diye kapatıyor, müşteri ise "bir kısmı gelmedi" diyor.
- Kaynak: `sql/analysis/12_sepet_yapisi.sql`, `outputs/lojistik_model.csv`

### F9. Kötü yorumların nedenleri: Teslimat tamamlanmıyor

![](../charts/08_sikayet_temalari.png)

9.127 metinli kötü yorum kural tabanlı olarak (Portekizce anahtar kelimelerle) temalara ayrıldı (`scripts/03_yorum_temalari.py`):

| Ana tema | Geç siparişler | Zamanında siparişler |
|---|---:|---:|
| Ürün hiç gelmedi | **%56,7** | %11,6 |
| Eksik ürün / parçalı teslimat | %2,4 | **%19,6** |
| Yanlış / farklı ürün | %1,3 | %12,0 |
| Gecikme | %13,2 | %6,3 |
| Kalite / beklentiyi karşılamadı | %2,4 | %9,1 |
| Hasarlı / kusurlu ürün | %0,6 | %8,5 |
| Sınıflandırılamadı | %14,2 | %23,3 |

- Zamanında "teslim edildi" görünen siparişlerin kötü yorumlarının **%31'i "ürün eksik veya hiç gelmedi"** diyor. Teslim kaydı ile müşterinin deneyimi birbirini tutmuyor.
- **Doğrulama (Ek A):** Kurallar 60 yorumluk bir ayarlama örnekleminde geliştirildi. İsabet, **ayarlamada hiç kullanılmamış** ikinci bir 60 yorumluk örneklemde elle etiketlenerek ölçüldü: **isabet (precision) %86,5**, "teslimat tamamlanmadı" ailesi düzeyinde **%92,3**, kapsama (recall) **%77,6.**

### F10. Müşteri geri gelmiyor, ama bunun sebebi teslimat değil

![](../charts/10_kohort_retention.png)

- 94.232 müşterinin yalnızca **%2,2'si** pencere boyunca ikinci kez alışveriş yaptı. Bir sonraki ay tekrar alışveriş yapma oranı ortalama **%0,5.**
- İlk siparişi **geç** gelen müşterinin 90 gün içinde tekrar alışveriş yapma oranı **%1,02**, **zamanında** gelenin **%1,33** (T4: fark −0,31 puan, p = 0,048, sınırda anlamlı). İlk siparişe 1–2 yıldız verenlerde oran %1,02, 4–5 yıldız verenlerde %1,38 (T5: p = 0,003).
- **Yorum:** Fark gerçek ama mutlak olarak çok küçük. Bütün teslimat sorunları ortadan kalksa bile tekrar alım %1,3 civarında kalırdı. **Düşük sadakat yapısal bir sorun** (pazaryeri modeli, müşteriyi geri çağıran bir mekanizmanın olmaması). Teslimat iyileştirmeleriyle çözülmez, ayrı bir girişim gerektirir. Bu nedenle business case ciro yerine deneyim KPI'larıyla kuruldu.
- Kaynak: `sql/analysis/13_kohort_retention.sql`, `14_ilk_deneyim_tekrar_alim.sql`, `scripts/05_kohort.py`

### F11. Black Friday kapasitesi önceden planlanmalı

![](../charts/11_talep_tahmini.png)

- Black Friday 2017 haftasında **3.008** sipariş geldi. Önceki 8 haftanın ortalaması 1.079 idi, yani **2,8 kat.** Ertesi hafta hâlâ 1,9 kat. Aynı ay geç teslimat %4'ten %12,4'e çıktı (F3).
- Geriye dönük testte (son 16 hafta, 1–4 hafta ileri) en düşük ortalama hatayı **4 haftalık ortalama** verdi (MAPE ≈ %24). Hata yüksek, çünkü seride grev ve Dünya Kupası dönemi gibi şoklar var. Bu yüzden tahmin bir aralık olarak verildi.
- **Black Friday 2018 haftası tahmini: ~5.300 sipariş** (aralık 1.530–9.020). Normal haftalık seviye ~1.900. Kargo kapasitesi bu aralığın üst bandına göre önceden ayarlanmalı.
- Kaynak: `scripts/07_talep_tahmini.py`

## 3. Bulgu → gereksinim eşlemesi

| Bulgu | İlgili iş gereksinimi (docs/04) |
|---|---|
| F1, F2 | BR-02 Risk bazlı teslim tarihi, BR-03 Proaktif gecikme bildirimi |
| F3, F11 | BR-05 Zirve/kriz kapasite yönetimi |
| F4, F5 | BR-01 Satıcı kargoya teslim SLA programı |
| F6 | BR-04 Anketin teslimattan sonra tetiklenmesi |
| F7 | BR-02 Risk bazlı teslim tarihi |
| F8, F9 | BR-06 Parçalı gönderim yönetimi |
| F10 | BR-07 Sadakat girişimi için ayrı keşif (bu projenin kapsamı dışında) |

---

## Ek A: Yorum sınıflandırması doğrulaması

| Ölçüt | Değer | Tanım |
|---|---:|---|
| Örneklem | 60 | Ayarlamada hiç kullanılmamış (holdout) rastgele kötü yorum |
| Tema atanan | 52 | |
| Doğru | 45 | Elle verilen etiketle aynı |
| **İsabet (precision)** | **%86,5** | Doğru / tema atanan |
| Aile düzeyinde isabet | %92,3 | "Hiç gelmedi" ile "eksik geldi" tek aile sayıldığında |
| **Kapsama (recall)** | **%77,6** | Doğru / etiketlenebilir (58) |

Hataların çoğu "hiç gelmedi" ile "eksik geldi" arasındaki ayrımdan kaynaklanıyor (örn. "şampuanı aldım, kremi almadım"). İkisi de aynı aksiyona (teslimatın tamamlanması) işaret ettiği için bulgunun yönünü değiştirmiyor. Etiketler: `data/manual/yorum_holdout_etiketleri.csv`; karşılaştırma: `outputs/yorum_dogrulama_holdout_etiketli.csv`.

## Ek B: Analizin sınırları

- **Gözlemsel veri:** Gecikme ile puan arasındaki ilişki deney değil, gözlem. Etki karıştırıcı değişkenler sabit tutularak sınandı (T2, T3) ve aynı sürede teslimat karşılaştırmasıyla (F2) desteklendi. Davranış varsayımına dayanan öneriler (proaktif bildirim, parçalı gönderim bilgilendirmesi) önce A/B testiyle doğrulanacak (docs/07).
- **Dönüşüm verisi yok:** Ödeme sayfasında gösterilen teslim süresinin satışa etkisi ölçülemedi. Bu yüzden "daha kısa vaat satışı artırır" iddiası sayıya dökülmedi.
- **Müşteri hizmetleri maliyeti yok:** Geç teslimatın çağrı merkezi maliyeti hesaplanamadı (EKSİK). Business case parametrik bırakıldı.
- **Simülasyon varsayımı:** ETA simülasyonu gerçek teslim tarihlerini sabit tutuyor, yalnızca vaadi değiştiriyor. Memnuniyet etkisi gözlenen (teslim süresi bandı × geç mi) oranlarıyla tahmin edildi.
- **Geç teslimatın "ürün geldikten sonraki" etkisi kısmen bilinmiyor:** Son 12 ayda ürün geldikten sonra yazılmış geç sipariş yorumu 1–3 gün gecikmede 1.304, 4–7 günde yalnızca 150, 8+ günde neredeyse hiç yok. Bu yüzden business case'te önlenen geç teslimatın değeri ve anket düzeltmesinin büyüklüğü tek bir parametreyle (8+ gün gecikmenin ürün geldikten sonraki puanı) tutarlı senaryolar olarak verildi.
- **Tek Black Friday:** Mevsimsel katsayı tek bir gözleme dayanıyor. Tahmin aralığı bu yüzden geniş.
