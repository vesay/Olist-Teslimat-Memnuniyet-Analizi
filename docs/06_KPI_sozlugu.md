# 06 · KPI Sözlüğü

Tüm KPI'ların tek tanımı `order_fact` tablosundadır (`sql/build/order_fact.sql`). Aynı rakamın farklı raporlarda farklı çıkmaması için hesaplama bir kez yapılır.
**Geçerli teslimat** = `order_status = 'delivered'` + teslim tarihi dolu + zaman sırası tutarlı (`is_valid_delivery = 1`).

| ID | KPI | Formül | Kaynak | Bugün (pencere / son 12 ay) | Hedef | Sahip | Sıklık |
|---|---|---|---|---:|---:|---|---|
| KPI-01 | **Geç teslimat oranı** | geç teslimat / geçerli teslimat; geç = `date(teslim) > söz verilen tarih` | `01_kpi_ozet.sql` | %6,8 / %7,8 | ≤ %6,0 | Operasyon Dir. | Haftalık |
| KPI-02 | Ortalama teslim süresi | ort(teslim − satın alma), gün | `01_kpi_ozet.sql` | 12,6 gün | izleme | Lojistik | Haftalık |
| KPI-03 | Ortalama söz verilen süre | ort(söz verilen tarih − satın alma günü) | `01_kpi_ozet.sql` | 24,3 gün | artış ≤ 1 gün | Ürün | Haftalık |
| KPI-04 | **Kötü yorum oranı** | 1–2 yıldızlı yorum / tüm yorumlar | `01_kpi_ozet.sql` | %14,7 / %13,4 (BR-04 sonrası tahmini %11,6) | ≤ %10,5 (yeni anket düzeninde) | CX | Haftalık |
| KPI-05 | Geç siparişte kötü yorum oranı | geç siparişlerde 1–2 yıldız / geç siparişlerin yorumları | `03_gecikme_ve_puan.sql` | %62,4 (BR-04 sonrası tahmini %38,1) | E1 sonucuna göre | CX | Haftalık |
| KPI-06 | **Ürün gelmeden verilen puan payı** | `review_before_delivery = 1` / geç siparişlerin yorumları | `08_anket_zamanlamasi.sql` | %74,5 | ≤ %5 | CX | Haftalık |
| KPI-07 | Kargoya geç veriş oranı (platform) | kargoya veriş > son kargoya teslim tarihi / geçerli teslimat | `05_gecikme_kok_neden.sql` | %9,0 | ≤ %6,0 | Satıcı Başarı | Haftalık |
| KPI-08 | İşaretli satıcı sayısı ve oranları | KT-01 kuralına göre Kırmızı / Sarı satıcı | `04_istatistik.py` | 54 / 67 | kırmızıda ≤ %15, sarıda ≤ %10 | Satıcı Başarı | Haftalık |
| KPI-09 | Çok kalemli siparişte kötü yorum | `n_items > 1` siparişlerde 1–2 yıldız payı | `12_sepet_yapisi.sql` | %26,7 | E2 sonucuna göre | Ürün | Aylık |
| KPI-10 | Kargo süresi alarm gecikmesi | sapma başlangıcı → alarm (gün) | FR-18 log | ölçülmüyor | ≤ 1 gün | Lojistik | Olay bazlı |
| KPI-11 | 90 günlük tekrar alım oranı | ilk siparişten sonra 1–90 gün içinde yeni sipariş veren / ilk kez alan müşteri | `14_ilk_deneyim_tekrar_alim.sql` | %1,31 | izleme (BR-07) | Pazarlama | Aylık |
| KPI-12 | Kriz ayı geç teslimat oranı | kargo alarmı aktif aylarda KPI-01 | `06_kargo_krizi.sql` | %16,6 (Şub–Mar 2018) | ≤ %8 | Lojistik | Aylık |

## Tanım notları

- **Neden ürün tutarı, ödeme tutarı değil?** 312 siparişte ödeme ile kalem toplamı arasında 1 BRL'den fazla fark var (taksit faizi, kupon). Ciro = kalem tutarı (`items_value`), kargo ayrı (`freight_value`). DQ-10.
- **Geç teslimat gün bazında ölçülür.** Söz verilen tarih saat bilgisi içermez (her zaman 00:00). Bu yüzden teslim tarihinin gün kısmı karşılaştırılır. Aynı gün içinde teslim zamanında sayılır.
- **Aynı gün verilen ikinci sipariş tekrar alım değildir.** Bölünmüş sepetleri elemek için KPI-11 ilk siparişten en az 1 gün sonra verilen siparişleri sayar. İkinci siparişlerin %31'i ilk siparişten sonraki 24 saat içinde veriliyor.
- **Anket kuralı değişince KPI-04 ve KPI-05 kırılır.** BR-04, ürün gelmeden verilen puanları ölçümden çıkardığı için bu iki KPI müşteri deneyimi değişmeden düşer (KPI-04 tahmini %13,4 → %11,6). Bu nedenle BR-04 tarihinde seri **yeniden başlatılır**, hedefler yeni düzene göre tanımlanır ve eski seriyle doğrudan karşılaştırılmaz. Aksi halde ölçüm değişikliği bir başarı gibi raporlanır.
- **KPI-06 hedefi neden sıfır değil?** Teslimattan önce verilen bir kısım geri bildirim meşrudur (iptal, yanlış adres). BR-04 sonrası bunlar "teslimat sorunu" formuna yönlenir.
