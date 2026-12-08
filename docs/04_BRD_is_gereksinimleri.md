# 04 · İş Gereksinimleri Dokümanı (BRD)

| | |
|---|---|
| Proje | Teslimat Sözü ve Memnuniyet İyileştirme |
| Sürüm | 1.0 |
| Kaynak bulgular | docs/03 (F1–F11) |
| Onaylayan | Operasyon Direktörü |

## 1. İş gereksinimleri (BR)

| ID | İş gereksinimi | Gerekçe (bulgu) | Başarı ölçütü | Öncelik |
|---|---|---|---|---|
| **BR-01** | Platform, satıcıların ürünü kargoya son teslim tarihine kadar verip vermediğini izlemeli, geciken satıcıyı uyarmalı ve tekrarlayan gecikmeye kademeli yaptırım uygulamalıdır. | F4, F5 | KPI-08: işaretli satıcılarda kargoya geç veriş ≤ %15 (kırmızı), ≤ %10 (sarı) | Must |
| **BR-02** | Müşteriye gösterilen teslim tarihi, siparişin gecikme riskine göre belirlenmeli; risk yüksekse uzatılmalıdır. | F1, F2, F7 | KPI-01 geç teslimat ≤ %6,0; KPI-03 ortalama vaat artışı ≤ 1 gün | Should |
| **BR-03** | Söz verilen tarihin tutulamayacağı anlaşıldığında müşteri, tarihten önce yeni bir tarih ve açıklamayla bilgilendirilmelidir. | F2, F9 | E1 deneyinde kötü yorum oranında anlamlı düşüş | Should |
| **BR-04** | Memnuniyet anketi, siparişin tüm paketleri teslim edildikten sonra gönderilmelidir. Teslim edilmemiş siparişlerde ürün puanı yerine "teslimat sorunu" bildirimi alınmalıdır. | F6 | KPI-06: ürün gelmeden verilen puan payı ≤ %5 | Must |
| **BR-05** | Lojistik, haftalık sipariş tahmini ve kargo süresi göstergesiyle zirve ve kriz dönemlerini önceden görmeli, eşik aşıldığında ek kapasite devreye alınmalıdır. | F3, F11 | KPI-01 Kasım ayında ≤ %8; KPI-10 alarm süresi ≤ 1 gün | Must |
| **BR-06** | Çok kalemli siparişlerde her paket ayrı izlenmeli; müşteri ödeme sırasında ve gönderimde paketlerin ayrı gelebileceği konusunda bilgilendirilmelidir. Sipariş yalnızca tüm paketler teslim edildiğinde "teslim edildi" sayılmalıdır. | F8, F9 | E2 deneyinde çok kalemli siparişlerde kötü yorum oranında anlamlı düşüş | Should |
| **BR-07** | Tekrar alım (%2,2) için ayrı bir keşif çalışması başlatılmalıdır. *(Bu projenin kapsamı dışında, yalnızca öneri.)* | F10 | Keşif raporu | Could |

## 2. Fonksiyonel gereksinimler (FR)

### BR-01 · Satıcı kargoya teslim SLA programı
| ID | Gereksinim |
|---|---|
| FR-01 | Sistem her sipariş kalemi için "son kargoya teslim tarihi"ni (`shipping_limit_date`) satıcı panelinde geri sayım olarak göstermelidir. |
| FR-02 | Son kargoya teslim tarihine 24 saat kala kargo taraması yoksa satıcıya otomatik uyarı (e-posta + panel bildirimi) gönderilmelidir. |
| FR-03 | Sistem her hafta, son 90 günde en az 30 teslimatı olan satıcılar için kargoya geç veriş oranını ve Wilson %95 güven aralığını hesaplamalıdır. Bir satıcı ancak **2 ardışık haftalık** karnede aynı renge düşerse işaretlenmelidir (tek haftalık şans dalgalanmalarına karşı). |
| FR-04 | Satıcı, karar tablosu KT-01'e göre Kırmızı / Sarı / Normal olarak işaretlenmeli ve sonuç satıcı karnesinde gösterilmelidir. |
| FR-05 | Kırmızı satıcı için Satıcı Başarı ekibine görev açılmalıdır. Kırmızı durum 4 hafta üst üste devam ederse KT-02'deki yaptırım adımı uygulanmalıdır. |

### BR-02 · Risk bazlı teslim tarihi
| ID | Gereksinim |
|---|---|
| FR-06 | ETA servisi her sipariş için P85 teslim süresi tahmini üretmelidir. Girdiler: rota, kargo ücreti, ağırlık, kalem sayısı, satıcı geçmişi, son 14 gün eyalet teslim süresi. |
| FR-07 | Müşteriye gösterilen tarih = max(mevcut kural, ETA P85) olmalıdır (KT-03). |
| FR-08 | Model her ay, yalnızca tahmin anından önce teslim edilmiş siparişlerle yeniden eğitilmelidir. Eğitim sonrası geriye dönük test raporu üretilmelidir. |
| FR-09 | ETA servisi yanıt vermezse mevcut kural kullanılmalıdır (geri düşüş). |

### BR-03 · Proaktif gecikme bildirimi
| ID | Gereksinim |
|---|---|
| FR-10 | Sistem günde bir kez, yoldaki her sipariş için güncel teslim tahminini yeniden hesaplamalıdır. |
| FR-11 | Güncel tahmin, söz verilen tarihi aşıyorsa ve söz verilen tarihe ≥ 2 gün varsa müşteriye yeni tarih ve özür içeren bildirim gönderilmelidir. |
| FR-12 | Bir siparişe en fazla 2 gecikme bildirimi gönderilmelidir. |
| FR-13 | Bildirim, deney süresince müşteri kimliğinin karmasına göre %50 müşteriye gönderilmelidir (E1). Atama kaydı saklanmalıdır. |

### BR-04 · Anket tetikleyicisi
| ID | Gereksinim |
|---|---|
| FR-14 | Anket, siparişin tüm paketlerinin "teslim edildi" durumuna geçmesinden 24 saat sonra gönderilmelidir. |
| FR-15 | Söz verilen tarihten 3 gün sonra hâlâ teslim edilmemiş siparişte ürün anketi yerine "teslimat sorunu" formu gönderilmelidir. Bu form satıcının ürün puanına girmemelidir. |
| FR-16 | Teslimattan önce verilmiş eski puanlar raporlarda işaretlenmeli (`review_before_delivery = 1`) ve satıcı puanı hesaplamasında ayrı gösterilmelidir. |

### BR-05 · Zirve / kriz kapasite yönetimi
| ID | Gereksinim |
|---|---|
| FR-17 | Sistem her pazartesi, önümüzdeki 8 hafta için haftalık sipariş tahminini (alt / orta / üst) üretmelidir. Black Friday haftası için geçen yılın katsayısını uygulamalıdır. |
| FR-18 | Son 7 günde teslim edilen siparişlerin ortalama kargo süresi, son 8 haftanın ortalamasını %30 aşarsa Lojistik'e alarm gönderilmelidir (eyalet kırılımıyla). |
| FR-19 | Alarm durumunda, etkilenen eyaletlere yeni verilen siparişlerde ETA servisi kriz sinyalini (son 14 gün süresi) kullanmalıdır. |

### BR-06 · Parçalı gönderim
| ID | Gereksinim |
|---|---|
| FR-20 | Çok satıcılı veya çok kalemli siparişte ödeme sayfasında "ürünleriniz farklı paketlerde, farklı günlerde gelebilir" bilgisi ve paket başına tahmini tarih gösterilmelidir. |
| FR-21 | Her paket için ayrı takip numarası ve durum (hazırlanıyor / kargoda / teslim edildi) sipariş ekranında gösterilmelidir. |
| FR-22 | Sipariş durumu ancak tüm paketler teslim edildiğinde "teslim edildi" olmalıdır. Kısmi teslimde "kısmen teslim edildi" gösterilmelidir. |

## 3. Fonksiyonel olmayan gereksinimler (NFR)

| ID | Gereksinim |
|---|---|
| NFR-01 | ETA servisi ödeme sayfasında p95 ≤ 200 ms yanıt vermelidir; aksi halde FR-09 geri düşüşü devreye girer. |
| NFR-02 | Satıcı karnesi her pazartesi 06:00'ya kadar güncellenmelidir. |
| NFR-03 | Bildirimler kişisel veri mevzuatına (Brezilya LGPD) uygun olmalı, müşteri pazarlama iletişimi iznini kapatmış olsa bile işlemsel bildirim olarak gönderilebilmelidir. |
| NFR-04 | Satıcı işaretleme kuralının parametreleri (min. teslimat, güven düzeyi, eşik katsayısı) kod değişikliği olmadan yapılandırılabilir olmalıdır. |
| NFR-05 | Model ve kural değişiklikleri sürümlenmeli; her vaat kaydında hangi model sürümüyle hesaplandığı saklanmalıdır. |
| NFR-06 | Deney atamaları en az 12 ay saklanmalıdır (analiz tekrarlanabilirliği). |

## 4. İş kuralları ve karar tabloları

### KT-01 · Satıcı işaretleme

| Koşul | Kırmızı | Sarı | Normal | Değerlendirme dışı |
|---|:-:|:-:|:-:|:-:|
| Son 90 günde teslimat ≥ 30 | E | E | E | **H** |
| Wilson %95 alt sınır > 2 × platform oranı | **E** | H | H | – |
| Wilson %95 alt sınır > platform oranı | E | **E** | H | – |

> **Sarı ile Kırmızı arasındaki fark:** Yaklaşık 600 satıcı aynı anda test edildiği için, hiçbir satıcı gerçekte platformdan kötü olmasa bile ~15 satıcı şans eseri Sarı çıkar (çoklu karşılaştırma). Bu yüzden **Sarı yalnızca izleme ve destek** içindir, yaptırım tetiklemez. Yaptırım (KT-02) yalnızca Kırmızı'ya uygulanır; Kırmızı eşiği (alt sınır > 2 × platform oranı) yanlış pozitifi pratikte sıfırlar.
>
> Neden nokta tahmini değil de alt sınır? 30 siparişte 6 geç veriş (%20) şans eseri olabilir; 1.000 siparişte 200 olamaz. Alt sınır küçük satıcıyı haksız işaretlemekten korur. Mevcut veriyle bu kural 54 Kırmızı, 67 Sarı satıcı üretiyor (`outputs/satici_bayraklari.csv`).

### KT-02 · Kademeli yaptırım (Kırmızı satıcı)

| Kırmızıda geçen ardışık hafta | Aksiyon |
|---|---|
| 1 | Otomatik e-posta + karnede uyarı |
| 2 | Satıcı Başarı ekibi görüşmesi, iyileştirme planı |
| 4 | Arama sonuçlarında görünürlük düşürme, ETA'ya satıcı gecikme payı eklenmesi |
| 8 | Yeni ilan açma kısıtı (Hukuk onayı ile) |

### KT-03 · Gösterilen teslim tarihi

| ETA servisi yanıt verdi mi? | Kriz alarmı var mı? | Gösterilen süre |
|---|---|---|
| Evet | Hayır | max(mevcut kural, ETA P85) |
| Evet | Evet | max(mevcut kural, ETA P85 kriz sinyali ile) |
| Hayır | – | Mevcut kural |

### KT-04 · Bildirim ve anket

| Durum | Aksiyon |
|---|---|
| Güncel tahmin > söz verilen tarih, söz verilen tarihe ≥ 2 gün | Gecikme bildirimi (E1 tedavi grubu) |
| Tüm paketler teslim edildi + 24 saat | Ürün memnuniyet anketi |
| Söz verilen tarih + 3 gün, teslim edilmedi | Teslimat sorunu formu (satıcı ürün puanına girmez) |
| Kısmi teslim | "Kısmen teslim edildi" durumu, anket beklemede |

## 5. Veri gereksinimleri

| Veri | Kaynak | Mevcut mu? | Not |
|---|---|:-:|---|
| Sipariş zaman damgaları (onay, kargo, teslim) | Sipariş sistemi | ✅ | `orders` |
| Son kargoya teslim tarihi (kalem bazında) | Sipariş sistemi | ✅ | `order_items.shipping_limit_date` |
| Paket bazlı kargo taramaları | Kargo entegrasyonu | ❌ | BR-06 için yeni: paket tablosu |
| Ödeme sayfası dönüşümü | Web analitiği | ❌ | BR-02 koruma metriği için gerekli |
| Çağrı merkezi kayıtları (sipariş bazında) | CRM | ❌ | Business case'i paraya çevirmek için |
| Bildirim gönderim ve açılma kayıtları | CRM | ❌ | E1 analizi için |

## 6. İzlenebilirlik matrisi (RTM)

| Bulgu | BR | FR | User story (docs/05) | Kabul / UAT | KPI (docs/06) |
|---|---|---|---|---|---|
| F4, F5 | BR-01 | FR-01 … FR-05 | US-01, US-02, US-03 | UAT-01 … UAT-04 | KPI-07, KPI-08 |
| F1, F2, F7 | BR-02 | FR-06 … FR-09 | US-04, US-05 | UAT-05, UAT-06 | KPI-01, KPI-03 |
| F2, F9 | BR-03 | FR-10 … FR-13 | US-06, US-07 | UAT-07, UAT-08 | KPI-04, KPI-05 |
| F6 | BR-04 | FR-14 … FR-16 | US-08, US-09 | UAT-09, UAT-10 | KPI-06 |
| F3, F11 | BR-05 | FR-17 … FR-19 | US-10, US-11 | UAT-11, UAT-12 | KPI-01, KPI-10 |
| F8, F9 | BR-06 | FR-20 … FR-22 | US-12, US-13 | UAT-13, UAT-14 | KPI-09 |
| F10 | BR-07 | — | — | — | KPI-11 (izleme) |

Her FR en az bir user story'ye, her story en az bir UAT senaryosuna bağlıdır. Bu kural `tests/test_pipeline.py` içinde otomatik kontrol edilir.
