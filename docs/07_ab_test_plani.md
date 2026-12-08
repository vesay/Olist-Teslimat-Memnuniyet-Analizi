# 07 · A/B Test Planı

Davranış varsayımına dayanan iki öneri (L4, L5) platform geneline açılmadan önce kontrollü deneyle ölçülecek. Taban oranlar ve haftalık uygun hacim veriden hesaplandı (`scripts/08_ab_test_tasarimi.py`). İstatistik: iki oranlı z-testi, çift yönlü α = 0,05, güç = %80, 1:1 bölme.

## E1 · Proaktif gecikme bildirimi (BR-03, L5)

| | |
|---|---|
| **Hipotez** | Gecikeceği öngörülen siparişte müşteriye söz verilen tarihten önce yeni tarih ve özür gönderilirse, kötü yorum oranı düşer. Çünkü müşteri bekleme süresini önceden bilir (F2: memnuniyeti söz belirliyor). |
| **Birim** | Müşteri (karma ile atama; aynı müşterinin tüm siparişleri aynı grupta) |
| **Uygun kitle** | Güncel tahmini söz verilen tarihi aşan ve söz verilen tarihe ≥ 2 gün olan siparişler |
| **Kontrol** | Mevcut durum: bildirim yok |
| **Tedavi** | Yeni tarih + özür mesajı (SMS + e-posta), en fazla 2 kez |
| **Birincil metrik** | Kötü yorum oranı (1–2 yıldız), **taban %38,1** (anket düzeltmesi sonrası tahmin; aralık %26,8–%49,4) |
| **İkincil** | Ortalama puan, "Ürün hiç gelmedi" temalı yorum payı, iptal oranı |
| **Koruma metrikleri** | İptal oranı artmamalı; çağrı merkezi araması artmamalı (veri: CRM); bildirim şikâyeti |
| **Haftalık uygun hacim** | ~111 sipariş (son 12 ay; **üst sınır**, aşağıya bakın) |

**Taban oran neden bugünkü %62,4 değil?** Deney kuralı 5 gereği E1, anket kuralı (BR-04) devreye girdikten sonra başlar. Bugün geç siparişlerin yorumlarının %74,5'i ürün gelmeden yazılıyor ve bu yorumların çoğu kötü. BR-04'ten sonra bu yorumlar ürün geldikten sonra yazılacak ve taban oran düşecek. Taban, gecikme bandı bazında ürün geldikten sonra yazılan yorumların kötü yorum oranından tahmin edildi (`common.post_survey_fix_late_bad_rate`). Bugünkü %62,4 ile planlansaydı örneklem yanlış hesaplanırdı.

| Saptanacak en küçük etki (mutlak) | Göreli | Kol başına n | Toplam n | **Süre** |
|---:|---:|---:|---:|---:|
| 3 puan (38,1 → 35,1) | %7,9 | 4.046 | 8.092 | 72,6 hafta |
| 5 puan | %13,1 | 1.439 | 2.878 | 25,8 hafta |
| **6 puan (38,1 → 32,1)** | %15,8 | 992 | 1.984 | **17,8 hafta** |
| 8 puan | %21,0 | 550 | 1.100 | 9,9 hafta |
| 10 puan | %26,3 | 347 | 694 | 6,2 hafta |

**Karar:** Saptanacak en küçük etki **6 puan, süre ~18 hafta.** Neden 6? Business case bu kaldıracın etkisini Baz senaryoda **6 puan** varsayıyor (L5). Deney 8 puana göre planlansaydı, gerçek etki 6 puan olduğunda bile onu yakalama şansı yalnızca **~%56** olurdu. Yani business case doğru olsa bile deney büyük olasılıkla "etki yok" derdi. Deneyin gücü, savunulan varsayımla aynı büyüklüğe göre ayarlandı.
- **Taban belirsizliği:** Taban %26,8–%49,4 aralığında. En kötü durumda (taban %50'ye yakın) aynı etki için ~19,5 hafta gerekir. Pilotun ilk 4 haftasında gerçek taban ölçülecek ve süre yeniden hesaplanacak.
- **Hacim üst sınırı:** 111 sipariş/hafta gerçekleşen geç siparişlerin sayısı. Uygun kitle ise geç kalacağı **önceden** tahmin edilen siparişler; modelin bunların hepsini yakalaması beklenmez. Gerçek hacim düşük çıkarsa süre uzar. Bu durumda kitle, ETA modelinin "geç kalma olasılığı ≥ %50" dediği siparişlere genişletilir.
- 18 haftalık deney 6 puandan küçük bir etkiyi kaçırırsa, sonuç "etki yok" değil "etki < 6 puan" diye raporlanacak.
**Kitleyi büyütme seçeneği:** Uygun kitle, ETA modelinin "geç kalma olasılığı ≥ %50" dediği siparişlere genişletilirse haftalık hacim artar ve 5 puanlık etki makul sürede ölçülebilir. Pilot sonrası değerlendirilecek.

## E2 · Parçalı gönderim bilgilendirmesi (BR-06, L4)

| | |
|---|---|
| **Hipotez** | Çok kalemli siparişte ödeme sırasında "ayrı paketler" bilgisi ve paket bazlı takip gösterilirse, kötü yorum oranı düşer. Çünkü müşteri ilk paketi aldığında "eksik geldi" sanmaz (F8, F9). |
| **Birim** | Müşteri |
| **Uygun kitle** | `n_items > 1` siparişler |
| **Birincil metrik** | Kötü yorum oranı, **taban %25,4** (anket düzeltmesi sonrası; bugünkü ölçümle %26,7) |
| **İkincil** | "Eksik ürün" temalı yorum payı, ortalama puan |
| **Koruma metrikleri** | Sepette çok kalemli sipariş oranı düşmemeli (mesaj, çok ürün almayı caydırmamalı) |
| **Haftalık uygun hacim** | ~144 sipariş |

| Saptanacak en küçük etki (mutlak) | Göreli | Kol başına n | Toplam n | **Süre** |
|---:|---:|---:|---:|---:|
| 2 puan | %7,9 | 7.247 | 14.494 | 100,7 hafta |
| 3 puan | %11,8 | 3.175 | 6.350 | 44,1 hafta |
| **5 puan (25,4 → 20,4)** | %19,7 | 1.109 | 2.218 | **15,4 hafta** |
| 8 puan | %31,4 | 412 | 824 | 5,7 hafta |

**Karar:** Saptanacak en küçük etki **5 puan, süre ~15 hafta.** Business case'in Baz varsayımı (göreli %20 düşüş ≈ 5,1 puan) ile uyumlu. E1 ile aynı anda yürütülebilir, çünkü kitleler büyük ölçüde ayrı. Çakışan siparişler (geç kalan ve çok kalemli) iki deneyde de analiz edilir. Etkileşim ikincil analiz olarak raporlanır.

## Neden tekrar alım birincil metrik olamaz? (E3)

İş açısından asıl istenen sonuç tekrar alım. Ama taban oran **%1,31** olduğu için:

| Saptanacak etki | Kol başına n | Süre (haftada ~874 yeni müşteri) |
|---:|---:|---:|
| +0,3 puan (%1,31 → %1,61) | 25.059 | 57 hafta |
| +0,5 puan | 9.630 | 22 hafta |

Kaldı ki teslimat kaynaklı tekrar alım farkı zaten yalnızca 0,31 puan (F10). Bu yüzden tekrar alım, deneylerde **izleme metriği** olarak raporlanacak ve ancak 12 aylık birikimle değerlendirilecek.

## Deney kuralları

1. **Ara bakışla erken durdurma yok.** Sonuç yalnızca planlanan örneklem tamamlandığında okunur. Haftalık izleme yalnızca koruma metrikleri (iptal, şikâyet) için yapılır.
2. **Örneklem oranı uyumsuzluğu (SRM) kontrolü:** Gruplar arasındaki dağılım 50/50'den χ² testiyle p < 0,001 düzeyinde sapıyorsa analiz durdurulur ve atama hatası aranır.
3. **Analiz birimi = atama birimi:** Atama müşteri düzeyinde yapıldığı için standart hatalar müşteri düzeyinde kümelenir.
4. **Karar kuralı:** Birincil metrikte anlamlı iyileşme varsa ve hiçbir koruma metriğinde anlamlı bozulma yoksa → yaygınlaştır. Koruma metriği bozulursa → yaygınlaştırma, tasarımı gözden geçir.
5. **Ölçüm önkoşulu:** Deneyler **BR-04 (anket teslimattan sonra) devreye girdikten sonra** başlar. Aksi halde birincil metrik, ürün gelmeden verilen puanlarla bozulur.
