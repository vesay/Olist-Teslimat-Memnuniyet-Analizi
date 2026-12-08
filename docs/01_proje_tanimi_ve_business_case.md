# 01 · Proje Tanımı ve Business Case

## 1. Yönetici özeti

Olist, Brezilya'da küçük satıcıları büyük pazaryerlerine bağlayan bir e-ticaret platformu. 20 aylık gerçek sipariş verisi (98.577 sipariş, 3.048 satıcı) incelendi. İnceleme şu soruya cevap arıyordu: *"Müşteri neden memnun değil ve en çok neyi düzeltirsek en çok kazanırız?"*

**Kısa cevap:** Memnuniyetsizliğin ana kaynağı teslimat sözünün tutulmaması ve teslimatın eksik tamamlanması. Siparişlerin %6,8'i söz verilen tarihten sonra geliyor. Bu siparişlerde kötü yorum riski, eyalet, kategori ve dönem etkileri ayrıldıktan sonra bile **6,4–6,8 kat** daha yüksek. Bu farkın bir kısmı ölçüm hatası: Memnuniyet anketi yanlış zamanda gönderiliyor ve geç siparişlerin %74'ünde müşteri ürünü almadan puan veriyor. Ürünü aldıktan sonra puan veren müşteride bile gecikme kötü yorum riskini **2,7 kat** artırıyor. Gecikmelerin yaklaşık 5'te 1'i (%20,6) satıcıya atfedilebiliyor ve bu kısım **121 satıcıda** toplanıyor. Kalanı ağırlıkla kargoda geçen süreden ve kriz dönemlerinden geliyor.

**Öneri:** Önce ölçümü düzelt, sonra beş kaldıraç. Anket zamanlaması düzeltildiğinde ölçülen ortalama puan **4,13 → 4,20** olur ve kötü yorum oranı yalnızca ölçüm değiştiği için %13,4'ten %11,6'ya iner. Ardından beş kaldıraçla baz senaryoda yılda **~1.390 daha az geç teslimat** (oran %7,8 → %5,9) ve **~1.040 daha az kötü yorum** elde edilir. Kötü yorum oranı adım adım: **%13,4 → %11,6 → %10,2.**

## 2. İş problemi

| | |
|---|---|
| **Durum** | Siparişlerin %6,8'i geç teslim ediliyor; kötü yorum (1–2 yıldız) oranı %14,7. Kriz aylarında geç teslimat %16,6'ya çıkıyor. |
| **Etki** | Kötü yorum satıcı puanını ve platforma güveni düşürüyor. Çağrı merkezi yükünü artırıyor (veri yok). Satıcı kalite yönetimi eksik ölçümle yapılıyor. |
| **Kök nedenler** | (1) Sabit, koşullara uyum sağlamayan teslim vaadi. (2) Satıcının kargoya geç vermesi. (3) Zirve dönemlerinde kargo kapasitesi. (4) Çok kalemli siparişlerin parçalı ve bilgisiz teslimi. (5) Anketin teslimattan bağımsız tetiklenmesi. |
| **Soru** | Hangi müdahaleler, hangi sırayla, ne kadar iyileştirme getirir? |

## 3. Paydaşlar

| Paydaş | Rol | Beklenti / kaygı | Etki | İlgi |
|---|---|---|:-:|:-:|
| Operasyon Direktörü | Sponsor | Geç teslimatı ve çağrı merkezi yükünü azaltmak | Yüksek | Yüksek |
| Lojistik / Kargo Yönetimi | Uygulayıcı | Kargo firmalarıyla kapasite anlaşması, SLA | Yüksek | Yüksek |
| Satıcı Başarı Ekibi | Uygulayıcı | Satıcıları cezalandırmadan iyileştirmek | Orta | Yüksek |
| Ürün Yöneticisi (Sipariş Takip) | Uygulayıcı | Bildirim, ETA ve takip ekranları | Yüksek | Yüksek |
| Müşteri Deneyimi / CRM | Uygulayıcı | Anket zamanlaması, NPS'in doğru ölçülmesi | Orta | Yüksek |
| Veri / Analitik Ekibi | Destek | ETA modelinin bakımı, deney analizi | Orta | Orta |
| Satıcılar | Etkilenen | Adil puanlama, net kurallar | Düşük | Yüksek |
| Müşteriler | Etkilenen | Doğru teslim tarihi, eksiksiz teslimat | Düşük | Yüksek |

### RACI

| Aktivite | Operasyon Dir. | Lojistik | Satıcı Başarı | Ürün | CX/CRM | Veri | İş Analisti |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Problem tanımı ve kapsam | A | C | C | C | C | I | R |
| Veri analizi ve bulgular | I | C | C | I | C | C | R/A |
| Satıcı SLA kuralı | A | C | R | I | I | C | C |
| Risk bazlı ETA | I | C | I | A | I | R | C |
| Anket tetikleyicisi | I | I | I | R | A | C | C |
| Kapasite planı | A | R | I | I | I | C | C |
| A/B testleri | I | I | I | A | C | R | C |
| UAT | I | C | C | A | C | C | R |

R: Sorumlu · A: Onaylayan · C: Danışılan · I: Bilgilendirilen

## 4. Hedefler (SMART)

| # | Hedef | Bugün | Hedef | Ölçüm | Süre |
|---|---|---:|---:|---|---|
| H1 | Geç teslimat oranını düşürmek | %7,8 (son 12 ay) | ≤ %6,0 | KPI-01 | 2 çeyrek |
| H2 | Kötü yorum oranını düşürmek (**yeni anket düzeninde** ölçülür) | %11,6 (anket düzeltmesi sonrası tahmini baseline; bugün %13,4) | ≤ %10,5 | KPI-04 | BR-04'ten sonraki 2 çeyrek |
| H3 | Ürünü almadan verilen puan payını düşürmek (geç siparişlerde) | %74,5 | ≤ %5 | KPI-06 | 1 çeyrek |
| H4 | İşaretli satıcıların kargoya geç veriş oranını düşürmek | %33,6 (kırmızı) / %17,2 (sarı) | ≤ %15 / ≤ %10 | KPI-08 | 2 çeyrek |
| H5 | Black Friday ayında geç teslimatı sınırlamak | %12,4 (Kasım 2017) | ≤ %8 | KPI-01 (Kasım) | Kasım 2018 |

## 5. Kapsam

**Kapsam içi**
- Satıcının kargoya teslim süresi (SLA) izleme, uyarı ve yaptırım kuralları
- Ödeme ve sipariş takip ekranındaki teslim tarihi vaadinin risk bazlı belirlenmesi
- Proaktif gecikme bildirimi (SMS / e-posta / uygulama içi)
- Memnuniyet anketinin tetiklenme kuralı
- Çok kalemli siparişlerde paket bazlı takip ve bilgilendirme
- Zirve dönemi kargo kapasite planı ve erken uyarı göstergesi

**Kapsam dışı**
- Kargo firması değişikliği veya yeni kargo sözleşmesi müzakeresi (Lojistik'in ayrı projesi)
- Sadakat / tekrar alım programı (F10: ayrı bir keşif önerilir)
- Fiyatlama ve kargo ücreti politikası
- Satıcı sözleşmelerinin hukuki değişikliği (yaptırım kuralları için Hukuk'a danışılacak)

## 6. Business case

> Yıllıklaştırma son 12 ay hacmiyle yapıldı (74.708 teslimat, 74.218 yorum). Rakamların kanıt düzeyi açıkça belirtildi. Kaldıraçlar kısmen aynı siparişlere dokunduğu için toplama **%15 örtüşme indirimi** uygulandı. Kaynak: `scripts/09_business_case.py`.
>
> **Ölçüm düzeni:** Yol haritasında anket kuralı (BR-04) diğer kaldıraçlardan önce devreye giriyor. Bu yüzden kaldıraçların kötü yorum etkisi, bugünkü (ürün gelmeden yazılan yorumlarla şişmiş) ölçümle değil, **anket düzeltmesi sonrası** ölçümle hesaplandı. Aksi halde H2'nin bir kısmı yalnızca ölçüm değişikliğiyle "başarılmış" görünürdü.

![](../charts/12_business_case.png)

| Kaldıraç | Kanıt düzeyi | Önlenen geç teslimat / yıl (baz) | Önlenen kötü yorum / yıl (temkinli – baz – iyimser) |
|---|---|---:|---:|
| L1 Satıcı kargoya teslim SLA programı (121 işaretli satıcı) | Ölçüldü + varsayım | 230 | 24 – **67** – 140 |
| L2 Risk bazlı teslim tarihi (Hibrit P85) | Simülasyon | 620 | 77 – **181** – 252 |
| L3 Zirve dönemi kargo kapasite planı | Ölçüldü + varsayım | 781 | 79 – **228** – 454 |
| L4 Parçalı gönderim bilgilendirmesi ve paket bazlı takip | Varsayım: A/B testi E2 | — | 198 – **404** – 620 |
| L5 Proaktif gecikme bildirimi | Varsayım: A/B testi E1 | — | 170 – **340** – 567 |
| **Toplam (örtüşme indirimi sonrası)** | | **~1.390** | 466 – **~1.040** – 1.728 |

| Platform göstergesi (son 12 ay) | Bugün | Yalnızca anket düzeltmesi (L6) | Baz senaryo sonrası |
|---|---:|---:|---:|
| Geç teslimat oranı | %7,8 | %7,8 | **%5,9** |
| Kötü yorum oranı | %13,4 | %11,6 | **%10,2** |
| Ölçülen ortalama puan | 4,13 | **4,20** (aralık 4,17–4,23) | — |

Kötü yorum oranı adım adım: **%13,4 → %11,6 → %10,2.** İlk adım müşteri deneyimindeki bir iyileşme değil, ölçümün düzeltilmesi; ikinci adım kaldıraçların gerçek etkisi.

**Tutarlılık notu:** Senaryoların asıl bilinmezliği, 8+ gün geciken bir siparişin ürün geldikten sonra nasıl puanlanacağı (bu durumda yazılmış yorum yok). Bu puan düşükse geç teslimatı önlemek değerli olur (İyimser), ama ölçüm düzeltmesi küçük kalır. Puan yüksekse durum tersine döner (Temkinli). Bu yüzden üç senaryoda da nihai kötü yorum oranı **%10,1–10,2** aralığında kalıyor. Sonuç bu bilinmezliğe karşı sağlam.

**Varsayımlar (tek yerde):**
- **Önlenen geç teslimat başına kötü yorum düşüşü (L1–L3):** Anket düzeltmesi sonrası geç siparişin kötü yorum oranı ile zamanında siparişinki arasındaki fark: **17,7 / 29,2 / 40,7 puan** (Temkinli / Baz / İyimser). Bugünkü ham fark (%62,9 − %9,3 = 53,6 puan) **kullanılmadı**, çünkü bu farkın bir kısmı "ürün henüz gelmedi" anında yazılan yorumlardan geliyor ve BR-04 ile ölçümden kalkıyor. Hesap: geç siparişler gecikme bandına (1–3 / 4–7 / 8+ gün) ayrılır, her bandın ürün geldikten sonraki kötü yorum oranı bugünkü gecikme dağılımıyla ağırlıklandırılır.
- L1: İşaretli satıcıların kargoya geç veriş fazlasının (normal satıcılara göre) temkinli %30, baz %50, iyimser %75'i kapanır. Kapanan her geç veriş, geç teslimat olasılığını %23,6'dan %6,2'ye indirir (ölçüldü, son 12 ay).
- L2: Simülasyondaki etki aynen geçerlidir; temkinli senaryoda yalnızca %70 kapsam (örn. bazı kanallarda devreye alınamaz).
- L3: Kriz aylarında (Kasım 2017, Şubat–Mart 2018) normal aylara göre oluşan geç teslimat fazlasının %20 / %35 / %50'si kapasite planıyla kapanır.
- L4: Çok kalemli siparişlerde (anket düzeltmesi sonrası) kötü yorum oranı göreli olarak %10 / %20 / %30 düşer.
- L5: Geç siparişlerde kötü yorum oranı mutlak olarak 3 / 6 / 10 puan düşer. E1 deneyi Baz varsayımı (6 puan) %80 güçle saptayacak şekilde planlandı (docs/07).

### Neden ciro (BRL) yok?

Bir e-ticaret business case'inde ilk beklenen, etkinin para olarak gösterilmesi. Burada bu bilinçli olarak yapılmadı:
- İlk siparişi geç gelen müşterinin tekrar alım oranı yalnızca **0,31 puan** daha düşük (T4). Önlenen ~1.390 geç teslimat, bu farkla yılda en fazla **~590 BRL** ek ciro getirir. Bu rakam önemsiz.
- Kötü yorumun yeni müşteri dönüşümüne etkisi (satıcı puanı → satış) veride ölçülemiyor. Çağrı merkezi maliyeti için de veri yok.
- Bu yüzden yatırımın gerekçesi **müşteri deneyimi, satıcı kalitesi ve ölçüm doğruluğu.** Ciro hedefi için ayrı bir sadakat girişimi (BR-07) önerildi.

Müşteri hizmetleri birim maliyeti öğrenildiğinde etki kolayca paraya çevrilebilir: `yıllık tasarruf = önlenen geç teslimat × geç siparişte arama oranı × arama başı maliyet`.

## 7. RAID

| Tip | # | Açıklama | Etki | Aksiyon / sahip |
|---|---|---|:-:|---|
| Risk | R1 | Satıcı yaptırımları satıcı kaybına yol açabilir | Y | Kademeli yaptırım: önce uyarı ve destek, sonra görünürlük düşürme (Satıcı Başarı) |
| Risk | R2 | Uzatılan vaat dönüşümü düşürebilir (dönüşüm verisi yok) | O | Hibrit ETA'yı önce A/B ile aç; dönüşüm koruma metriği (Ürün) |
| Risk | R3 | Bildirimler müşteride "kötü haber" algısı yaratıp kötü yorumu artırabilir | O | E1 deneyi; koruma metrikleri (Veri) |
| Risk | R4 | Kargo firması zirve kapasitesini garanti etmeyebilir | Y | İkinci kargo firması ile yedek anlaşma (Lojistik) |
| Varsayım | A1 | Kargo firmalarının taşıma ve teslim tarihleri doğru kaydediliyor | Y | Örneklem denetimi (Veri) |
| Varsayım | A2 | Yorum puanı memnuniyetin geçerli bir ölçüsü | O | Anket düzeltmesi sonrası yeniden doğrula (CX) |
| Sorun | I1 | Dönüşüm ve çağrı merkezi verisi yok | O | Veri talebi açıldı (İş Analisti) |
| Bağımlılık | D1 | ETA modeli için günlük teslimat verisi akışı | Y | Veri ekibi, sprint 2 |
| Bağımlılık | D2 | Bildirim altyapısı (SMS/e-posta) | O | CRM ekibi |
