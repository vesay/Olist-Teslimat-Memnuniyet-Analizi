# Yönetici Özeti: Teslimat Sözü ve Müşteri Memnuniyeti

**Kime:** Operasyon Direktörü · **Konu:** Kötü yorumların kaynağı ve 5 öncelikli aksiyon · **Veri:** Olist, 98.577 sipariş, Ocak 2017 – Ağustos 2018

## Üç cümlede

1. Müşteri memnuniyetini en çok **söz verilen teslim tarihinin tutulması** belirliyor. Tarih 1–3 gün aşıldığında kötü yorum oranı %12,5'ten **%32'ye**, bir haftayı aştığında **%80'e** çıkıyor.
2. Memnuniyet **yanlış ölçülüyor:** Anket söz verilen tarihte gönderiliyor. Bu yüzden geç siparişlerde müşterilerin %74'ü ürünü almadan puan veriyor. Yukarıdaki farkın bir kısmı bu ölçüm hatasından geliyor. Ürünü aldıktan sonra puan veren müşteride gecikmenin etkisi **2,7 kat**: gerçek ama daha küçük.
3. Gecikmenin yaklaşık **5'te 1'i (%20,6)** satıcıya atfedilebiliyor ve **121 satıcıda** toplanıyor. Kalanı ağırlıkla kargoda geçen süreden geliyor ve **Black Friday ile Şubat–Mart 2018 krizinde** patlıyor (geç teslimat %4 → %17, Rio de Janeiro'da %34).

## Bulgular

| # | Bulgu | Kanıt |
|---|---|---|
| 1 | Geç teslimatta kötü yorum riski **6,8 kat**. Eyalet, kategori, sepet tipi ve ay sabitken de etki korunuyor. Yalnızca ürünü aldıktan sonra puan verenlerde **2,7 kat**. | Risk oranı 6,75 (%95 GA 6,56–6,94); tabakalı 6,43; ürün geldikten sonra 2,72 |
| 2 | Aynı sürede (16–20 gün) gelen sipariş: söz tutulduysa %11, tutulmadıysa **%43** kötü yorum. | Memnuniyeti süre değil söz belirliyor |
| 3 | Satıcı kargoya geç verdiğinde geç teslimat riski %5,4'ten **%21,1'e** çıkıyor. | Satıcıya atfedilebilir pay %20,6 |
| 4 | **121 satıcı** (teslimatların %18'i) kargoya geç verişlerin **%47'sini** oluşturuyor. | Wilson güven aralığı kuralı |
| 5 | Kriz aylarında satıcı hazırlık süresi neredeyse aynı kalıyor, kargoda geçen süre **%70 artıyor.** Söz verilen tarih ise sabit. | 7,7 → 13,2 gün |
| 6 | Zamanında gelse bile çok satıcılı sepette **%47** kötü yorum ("bir kısmı gelmedi"). | Tek kalemde %7,5 |
| 7 | "Vaadi kısaltırsak satış artar" fikri test edildi ve **reddedildi.** Daha kısa vaat, geç teslimatı artırıyor. | 8 politika simülasyonu, 81.604 sipariş |
| 8 | Müşterilerin yalnızca **%2,2'si** tekrar alışveriş yapıyor. Teslimat bunun ana sebebi değil (fark 0,3 puan). | Sadakat ayrı bir sorun |

## Öneriler ve beklenen etki (yıllık, baz senaryo)

| Öncelik | Aksiyon | Ne zaman | Önlenen kötü yorum | Kanıt |
|---|---|---|---:|---|
| **1** | **Anketi teslimattan sonra gönder** (ölçüm düzeltmesi) | Hemen (3 hafta) | Ölçülen puan 4,13 → **4,20**; kötü yorum oranı %13,4 → %11,6 (yalnızca ölçüm) | Ölçüldü |
| **2** | **Zirve dönemi kargo kapasite planı:** Black Friday 2018 haftası ~5.300 sipariş bekleniyor (normalin ~3 katı) | Kasım öncesi | 228 | Ölçüldü + varsayım |
| **3** | **Satıcı SLA programı:** geri sayım, uyarı, haftalık karne, kademeli yaptırım | 5 hafta | 67 | Ölçüldü + varsayım |
| 4 | **Parçalı gönderim bilgilendirmesi** ve paket bazlı takip | A/B testi: 15 hafta | 404 | Test edilecek |
| 5 | **Proaktif gecikme bildirimi** | A/B testi: 18 hafta | 340 | Test edilecek |
| 6 | **Risk bazlı teslim tarihi** (riskli siparişte vaadi uzat) | 8 hafta | 181 | Simülasyon |
| | **Toplam** (çifte sayım indirimi sonrası) | | **~1.040** (aralık 466–1.728) | |

**Sıralama mantığı:** Öncelik yalnızca etki büyüklüğüne göre değil; kanıt düzeyi, maliyet ve takvime göre verildi. Anket kuralı diğer her şeyin doğru ölçülmesinin önkoşulu. Kapasite planının Black Friday'den önce bitmesi gerekiyor. Satıcı SLA programının kötü yorum etkisi küçük (67), ama mevcut veriyle hemen kurulabiliyor ve satıcılara adil, ölçülebilir bir kural getiriyor. En büyük iki etki (parçalı gönderim, gecikme bildirimi) henüz **varsayım**; bu yüzden önce test ediliyor.

**Platform etkisi:** Geç teslimat **%7,8 → %5,9**. Kötü yorum adım adım **%13,4 → %11,6 → %10,2** (ilk adım ölçüm düzeltmesi, ikinci adım gerçek iyileşme).

> Kötü yorum etkileri anket düzeltmesi sonrası ölçümle hesaplandı. Bugünkü ölçüm kullanılsaydı, müşterinin ürünü almadan verdiği puanlar hem ölçüm düzeltmesinde hem kaldıraçlarda çifte sayılırdı.

## Karar beklenen konular

1. **Anket kuralı değişikliğine onay.** Düşük maliyetli ve hemen yapılabilir. Diğer bütün iyileştirmelerin doğru ölçülebilmesi buna bağlı.
2. **Lojistik'e Black Friday kapasite görevi.** Kargo firmasıyla ~5.300 sipariş/hafta (üst senaryo ~9.000) için kapasite görüşmesi ve yedek firma.
3. **Satıcı yaptırım kademelerine Hukuk ve Satıcı Başarı görüşü.**
4. **Dönüşüm ve çağrı merkezi verisine erişim.** Bu veriler olmadan etkiyi paraya çeviremiyoruz.

## Bilmediklerimiz

- 8+ gün geciken siparişin ürün geldikten sonra nasıl puanlanacağı bilinmiyor (veri yok). Bu yüzden kötü yorum etkisi aralık olarak verildi (466–1.728). Nihai kötü yorum oranı her senaryoda %10,1–10,2 aralığında kalıyor.
- Kötü yorumun ciroya etkisi ölçülemedi. Tekrar alım üzerinden etki ihmal edilebilir (~600 BRL/yıl). Gerekçe deneyim ve satıcı kalitesi.
- Bildirim ve parçalı gönderim önerilerinin etkisi varsayım. Bu yüzden önce A/B testi yapılacak.
- Black Friday katsayısı tek bir yıla dayanıyor. Tahmin aralığı geniş (1.530–9.020).

*Ayrıntı: docs/03 (bulgular), docs/01 (business case), docs/07 (deney planı).*
