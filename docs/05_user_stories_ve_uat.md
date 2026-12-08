# 05 · User Story Backlog ve UAT Senaryoları

Öncelik: MoSCoW · Büyüklük: story point (Fibonacci) · Kabul kriterleri: Gherkin (Verilen / Olduğunda / O zaman)

## Epikler

| Epik | BR | Story | Toplam puan |
|---|---|---|---:|
| E-SLA Satıcı kargoya teslim SLA'sı | BR-01 | US-01, US-02, US-03 | 21 |
| E-ETA Risk bazlı teslim tarihi | BR-02 | US-04, US-05 | 21 |
| E-BİL Proaktif gecikme bildirimi | BR-03 | US-06, US-07 | 13 |
| E-ANK Anket tetikleyicisi | BR-04 | US-08, US-09 | 8 |
| E-KAP Zirve kapasite yönetimi | BR-05 | US-10, US-11 | 13 |
| E-PKT Parçalı gönderim | BR-06 | US-12, US-13 | 21 |

## User story'ler

### US-01 · Satıcıya kargoya teslim geri sayımı (FR-01, FR-02) · Must · 5 puan
**Satıcı olarak**, her siparişin kargoya son teslim tarihini ve kalan süreyi görmek istiyorum, **böylece** hangi siparişi önce hazırlamam gerektiğini bilirim.

```gherkin
Senaryo: Son tarihe 24 saat kala uyarı
  Verilen satıcının "kargoya son teslim" tarihi yarın 18:00 olan bir siparişi var
  Ve sipariş için kargo taraması yok
  Olduğunda saat bugün 18:00'i geçer
  O zaman satıcıya e-posta ve panel bildirimi gönderilir
  Ve bildirimde sipariş numarası ve kalan süre yazar

Senaryo: Taranmış sipariş için uyarı gönderilmez
  Verilen siparişin kargo taraması son tarihten 30 saat önce yapılmış
  Olduğunda uyarı kontrolü çalışır
  O zaman bildirim gönderilmez
```

### US-02 · Haftalık satıcı karnesi ve işaretleme (FR-03, FR-04) · Must · 8 puan
**Satıcı Başarı uzmanı olarak**, kargoya geç veriş oranı platformdan anlamlı biçimde yüksek olan satıcıları her hafta görmek istiyorum, **böylece** desteğe en çok ihtiyaç duyanlara öncelik veririm.

```gherkin
Senaryo: Kırmızı işaret
  Verilen satıcının son 90 günde 200 teslimatı ve 70 geç verişi var
  Ve platform geç veriş oranı %8,9
  Olduğunda haftalık karne hesaplanır
  O zaman Wilson %95 alt sınırı %28,7 olur
  Ve satıcı "Kırmızı" olarak işaretlenir

Senaryo: Az siparişli satıcı değerlendirme dışı
  Verilen satıcının son 90 günde 25 teslimatı var
  Olduğunda haftalık karne hesaplanır
  O zaman satıcı "Değerlendirme dışı" görünür ve işaretlenmez

Senaryo: Yüksek oran ama yetersiz kanıt
  Verilen satıcının 30 teslimatı ve 5 geç verişi var (%16,7)
  Olduğunda haftalık karne hesaplanır
  O zaman Wilson alt sınırı %7,3 olur (< %8,9)
  Ve satıcı "Normal" kalır
```

### US-03 · Kademeli yaptırım (FR-05) · Should · 8 puan
**Operasyon Direktörü olarak**, sürekli geciken satıcılara önceden tanımlı adımların otomatik uygulanmasını istiyorum, **böylece** kurallar herkese eşit işler.

```gherkin
Senaryo: 4 hafta üst üste kırmızı
  Verilen satıcı 4 ardışık haftalık karnede "Kırmızı"
  Olduğunda 4. hafta karnesi yayımlanır
  O zaman satıcının arama görünürlüğü düşürülür
  Ve ETA hesaplamasına satıcı gecikme payı eklenir
  Ve satıcıya yaptırım gerekçesiyle bildirim gönderilir
```

### US-04 · Risk bazlı teslim tarihi (FR-06, FR-07) · Should · 13 puan
**Müşteri olarak**, ödeme sayfasında gerçekçi bir teslim tarihi görmek istiyorum, **böylece** planımı ona göre yaparım ve hayal kırıklığı yaşamam.

```gherkin
Senaryo: Model daha uzun süre öngörüyor
  Verilen mevcut kural 18 gün, ETA P85 tahmini 22 gün
  Olduğunda müşteri ödeme sayfasını açar
  O zaman gösterilen teslim süresi 22 gündür

Senaryo: Model daha kısa süre öngörüyor
  Verilen mevcut kural 18 gün, ETA P85 tahmini 12 gün
  Olduğunda müşteri ödeme sayfasını açar
  O zaman gösterilen teslim süresi 18 gündür
```

### US-05 · ETA geri düşüşü ve sürümleme (FR-08, FR-09) · Must · 8 puan
**Ürün yöneticisi olarak**, ETA servisi çökerse ödeme akışının etkilenmemesini istiyorum.

```gherkin
Senaryo: Servis zaman aşımı
  Verilen ETA servisi 200 ms içinde yanıt vermiyor
  Olduğunda müşteri ödeme sayfasını açar
  O zaman mevcut kural tarihi gösterilir
  Ve vaat kaydına "model_surumu = geri_dusus" yazılır
```

### US-06 · Gecikme bildirimi (FR-10, FR-11, FR-12) · Should · 8 puan
**Müşteri olarak**, siparişim gecikecekse bunu söz verilen tarihten önce öğrenmek istiyorum.

```gherkin
Senaryo: Gecikme tespit edildi
  Verilen siparişin söz verilen tarihi 5 gün sonra
  Ve güncel tahmin söz verilen tarihten 3 gün sonrası
  Olduğunda günlük tahmin işi çalışır
  O zaman müşteriye yeni tarih ve özür içeren bildirim gönderilir

Senaryo: Bildirim sınırı
  Verilen siparişe daha önce 2 gecikme bildirimi gönderilmiş
  Olduğunda yeni bir gecikme tespit edilir
  O zaman üçüncü bildirim gönderilmez
```

### US-07 · Deney ataması (FR-13) · Should · 5 puan
**Veri analisti olarak**, gecikme bildiriminin etkisini ölçebilmek için müşterilerin rastgele ve kalıcı biçimde gruplara atanmasını istiyorum.

```gherkin
Senaryo: Aynı müşteri her zaman aynı grupta
  Verilen müşteri kimliğinin karması "tedavi" grubunu veriyor
  Olduğunda müşterinin ikinci siparişi gecikir
  O zaman müşteri yine tedavi grubundadır
  Ve atama kaydı tarih, grup ve deney kimliğiyle saklanır
```

### US-08 · Anket teslimattan sonra (FR-14) · Must · 3 puan
**CX yöneticisi olarak**, anketin yalnızca ürün teslim edildikten sonra gitmesini istiyorum, **böylece** puanlar ürün ve satıcı deneyimini yansıtır.

```gherkin
Senaryo: Tüm paketler teslim edildi
  Verilen siparişin 2 paketi var ve ikisi de teslim edildi
  Olduğunda son teslimattan 24 saat geçer
  O zaman ürün memnuniyet anketi gönderilir

Senaryo: Söz verilen tarih geldi ama teslim edilmedi
  Verilen siparişin söz verilen tarihi bugün
  Ve sipariş teslim edilmedi
  Olduğunda anket kontrolü çalışır
  O zaman ürün anketi gönderilmez
```

### US-09 · Teslimat sorunu formu (FR-15, FR-16) · Must · 5 puan
**Satıcı olarak**, kargo kaynaklı bir gecikmenin ürün puanımı düşürmemesini istiyorum.

```gherkin
Senaryo: Gecikmiş sipariş için ayrı form
  Verilen siparişin söz verilen tarihinin üzerinden 3 gün geçti
  Ve sipariş teslim edilmedi
  Olduğunda kontrol çalışır
  O zaman müşteriye "teslimat sorunu" formu gönderilir
  Ve bu formdaki yanıt satıcının ürün puanına eklenmez
```

### US-10 · Haftalık talep tahmini (FR-17) · Must · 5 puan
**Lojistik yöneticisi olarak**, önümüzdeki 8 haftanın sipariş tahminini aralık olarak görmek istiyorum, **böylece** kargo firmasıyla kapasiteyi önceden konuşurum.

```gherkin
Senaryo: Black Friday haftası
  Verilen tahmin edilen haftalardan biri Black Friday haftası
  Olduğunda pazartesi tahmin işi çalışır
  O zaman o hafta için geçen yılın Black Friday katsayısı uygulanır
  Ve tahmin alt / orta / üst değerlerle gösterilir
```

### US-11 · Kargo süresi alarmı (FR-18, FR-19) · Must · 8 puan
**Lojistik yöneticisi olarak**, bir eyalette kargo süresi aniden uzadığında aynı gün haberdar olmak istiyorum.

```gherkin
Senaryo: Eyalet bazında alarm
  Verilen RJ'de son 8 haftanın ortalama kargo süresi 9 gün
  Ve son 7 günde teslim edilenlerin ortalaması 12 gün (+%33)
  Olduğunda günlük kontrol çalışır
  O zaman Lojistik'e RJ için alarm gönderilir
  Ve RJ'ye verilen yeni siparişlerde ETA kriz sinyalini kullanır
```

### US-12 · Paket bazlı takip (FR-21, FR-22) · Should · 13 puan
**Müşteri olarak**, çok ürünlü siparişimde hangi paketin nerede olduğunu görmek istiyorum.

```gherkin
Senaryo: Kısmi teslim
  Verilen siparişin 3 paketinden 2'si teslim edildi
  Olduğunda müşteri sipariş ekranını açar
  O zaman sipariş durumu "Kısmen teslim edildi" görünür
  Ve her paketin ayrı takip numarası ve durumu listelenir
```

### US-13 · Parçalı gönderim bilgilendirmesi (FR-20) · Should · 8 puan
**Müşteri olarak**, ürünlerimin ayrı paketlerde geleceğini ödeme sırasında bilmek istiyorum.

```gherkin
Senaryo: Çok satıcılı sepet
  Verilen sepette iki farklı satıcının ürünü var
  Olduğunda müşteri ödeme sayfasını açar
  O zaman "Ürünleriniz farklı paketlerde, farklı günlerde gelebilir" mesajı görünür
  Ve her paket için ayrı tahmini teslim tarihi gösterilir
```

## Hazır olma ve bitti tanımı

**Definition of Ready:** Bulguya bağlı (RTM), kabul kriterleri Gherkin ile yazılmış, veri gereksinimi belirli, story point verilmiş.
**Definition of Done:** Kabul kriterleri geçti, UAT senaryosu imzalandı, KPI ölçümü dashboarda eklendi, sürüm notu yazıldı.

## UAT senaryoları

| ID | Story | Senaryo | Tip | Beklenen sonuç |
|---|---|---|---|---|
| UAT-01 | US-01 | Son tarihe 24 saat kala, tarama yok | Pozitif | Uyarı gönderilir |
| UAT-02 | US-01 | Tarama son tarihten önce yapılmış | Negatif | Uyarı gönderilmez |
| UAT-03 | US-02 | 200 teslimat / 70 geç veriş; 30 / 5; 25 / 10 | Sınır değer | Kırmızı; Normal; Değerlendirme dışı |
| UAT-04 | US-03 | 4 ardışık kırmızı hafta, sonra 1 normal hafta | Pozitif + sıfırlama | 4. haftada yaptırım, normal haftada sayaç sıfırlanır |
| UAT-05 | US-04 | Mevcut 18 / ETA 22 ve mevcut 18 / ETA 12 | Pozitif | 22 ve 18 gün gösterilir |
| UAT-06 | US-05 | ETA servisi 500 ms gecikmeli | Negatif | Mevcut kural gösterilir, geri düşüş kaydı yazılır |
| UAT-07 | US-06 | Gecikme tespiti, söz verilen tarihe 1 gün ve 5 gün var | Sınır değer | 1 günde gönderilmez, 5 günde gönderilir |
| UAT-08 | US-07 | Aynı müşterinin iki siparişi | Tutarlılık | İki sipariş aynı grupta |
| UAT-09 | US-08 | 2 paketli sipariş, biri teslim edildi | Negatif | Anket gönderilmez |
| UAT-10 | US-09 | Söz verilen tarih + 3 gün, teslim yok | Pozitif | Teslimat sorunu formu; satıcı puanı değişmez |
| UAT-11 | US-10 | Black Friday haftasını içeren tahmin | Pozitif | Katsayı uygulanır, aralık gösterilir |
| UAT-12 | US-11 | RJ kargo süresi +%33 ve +%25 | Sınır değer | +%33'te alarm, +%25'te alarm yok |
| UAT-13 | US-12 | 3 paketin 2'si teslim edildi | Pozitif | "Kısmen teslim edildi" durumu |
| UAT-14 | US-13 | Tek satıcı tek kalem ve iki satıcılı sepet | Pozitif + negatif | Mesaj yalnızca iki satıcılı sepette görünür |

> UAT-03'teki Wilson alt sınırları: 70/200 → %28,7 (> 2 × %8,9 = %17,9 → Kırmızı); 5/30 → %7,3 (< %8,9 → Normal). `tests/test_pipeline.py` bu değerleri yeniden hesaplar.
