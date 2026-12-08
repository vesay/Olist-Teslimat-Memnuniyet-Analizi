# E-Ticaret Teslimat Analizi: Müşteri Neden Memnun Değil, Önce Neyi Düzeltmeli?

Gerçek bir Brezilya pazaryerinin (Olist) 98.577 siparişini inceleyerek **kötü yorumların kaynağını bulan**, kök nedenleri **istatistiksel olarak sınayan** ve bulguları **önceliklendirilmiş, ölçülebilir bir iyileştirme planına** (süreç tasarımı, gereksinimler, A/B testleri) dönüştüren uçtan uca bir iş analizi projesi.

> **English summary:** End-to-end business analysis of the real Olist e-commerce dataset (98.6k orders, 9 tables, 2017–2018). SQL (CTEs, window functions) on SQLite → 13-rule data-quality scorecard → root-cause analysis of late deliveries and bad reviews, validated with stratified risk ratios and logistic regression → a leakage-free quantile gradient-boosting ETA simulation that *rejected* the "shorten the promise" hypothesis → validated text classification of 9.1k Portuguese reviews (86.5% precision on a holdout) → seller flagging with Wilson intervals → cohort retention, weekly demand forecast and A/B test power analysis → AS-IS/TO-BE, BRD, user stories with Gherkin, UAT, KPI dictionary and an evidence-graded business case.

**Araçlar:** SQL (SQLite) · Python (pandas, scikit-learn, SciPy, matplotlib) · pytest · Mermaid (BPMN tarzı süreç, ER, Gantt)

---

## 2 dakikada proje

**Problem ne?** Bir pazaryerinde siparişlerin %6,8'i söz verilen tarihten sonra geliyor. Müşterilerin %14,7'si 1–2 yıldız veriyor. Yönetimin sorusu: *"Memnuniyetsizliğin asıl kaynağı ne ve sınırlı kaynakla önce neyi düzeltmeliyiz?"*

**Ne yaptım?**

| Adım | Ne yapıldı | Neden |
|---|---|---|
| 1. Veriye güven | 9 tabloyu birleştirdim. 13 veri kalitesi kuralı yazdım, örneğin veri setinin sonundaki gizli bir kesintiyi yakaladım. | Yanlış veri yanlış karara götürür |
| 2. Kök neden | 14 SQL sorgusuyla gecikmenin nerede, ne zaman, kimde oluştuğunu buldum | Belirtiyi değil nedeni düzeltmek için |
| 3. Kanıt | Bulguları güven aralıkları, tabakalı analiz ve regresyonla sınadım | "Korelasyon tesadüf mü?" sorusuna cevap vermek için |
| 4. Müşterinin sesi | 9.127 Portekizce şikâyeti temalara ayırdım ve sınıflandırmanın doğruluğunu elle ölçtüm | Rakamların arkasındaki nedeni görmek için |
| 5. Fikri test etme | "Teslim süresini kısa gösterelim" fikrini 8 politikayla simüle ettim. Fikir **çürüdü.** | Yanlış yatırımı önlemek için |
| 6. Çözüm tasarımı | AS-IS/TO-BE süreç, iş gereksinimleri (BRD), 13 user story, 14 UAT, KPI sözlüğü | Bulguyu uygulanabilir işe çevirmek için |
| 7. Deney planı | Varsayıma dayanan önerileri, örneklem büyüklüğü hesaplanmış A/B testlerine bağladım | Emin olmadan yaygınlaştırmamak için |
| 8. Etki | Her önerinin yıllık etkisini kanıt düzeyiyle hesapladım | Yönetimin önceliklendirebilmesi için |

**Ne buldum?**
- **Memnuniyeti süre değil, verilen söz belirliyor.** Aynı 16–20 günde gelen sipariş, söz tutulduysa %11, tutulmadıysa **%43** kötü yorum alıyor. Yalnızca ürünü aldıktan sonra puan verenlerde bu oran %22,5: fark küçülüyor ama yine yaklaşık 2 kat.
- **Memnuniyet yanlış ölçülüyor.** Geç siparişlerde müşterilerin **%74'ü ürünü almadan** puan veriyor, çünkü anket teslimattan değil söz verilen tarihten sonra gidiyor. Bu yüzden "geç teslimatta kötü yorum 6,8 kat" rakamının bir kısmı ölçüm hatası; ürünü aldıktan sonra puan veren müşteride etki **2,72 kat.**
- Gecikmenin yaklaşık 5'te 1'i (**%20,6**) satıcıya atfedilebiliyor ve **121 satıcıda** toplanıyor. Kalanı ağırlıkla kriz aylarında uzayan **kargo süresinden** geliyor.

**Ne öneriyorum?** Önce ölçümü düzelt, sonra beş aksiyon. Baz senaryoda yılda **~1.390 daha az geç teslimat** (%7,8 → %5,9) ve **~1.040 daha az kötü yorum.** Kötü yorum oranı adım adım %13,4 → %11,6 (yalnızca ölçüm düzeltmesi) → %10,2 (gerçek iyileşme).

📄 **[Yönetici Özeti](reports/yonetici_ozeti.md)** · **[Bulgular (ayrıntılı)](docs/03_veri_analizi_ve_bulgular.md)**

---

## Öne çıkan bulgular

| # | Bulgu | Rakam |
|---|---|---|
| F1 | Söz verilen tarihi 1–3 gün aşmak kötü yorumu 2,6 katına çıkarıyor | %12,5 → **%32,2** |
| F2 | Etki eyalet, kategori, sepet ve ay sabitken de korunuyor; ürünü aldıktan sonra puan verende de var | Risk oranı **6,75**; tabakalı **6,43**; ürün geldikten sonra **2,72** |
| F3 | Kriz aylarında satıcı hazırlık süresi neredeyse sabit, kargo süresi +%70 | Geç teslimat %4,0 → **%16,6** (RJ: %34,3) |
| F4 | Satıcı kargoya geç verince geç teslimat riski | %5,4 → **%21,1** (satıcıya atfedilebilir pay %20,6) |
| F5 | 121 satıcı (teslimatların %18'i), kargoya geç verişlerin **%47'si** | Wilson %95 GA kuralı |
| F6 | Geç siparişlerde ürün gelmeden verilen puan | **%74,5** · 1,84 vs 3,52 puan |
| F7 | "Vaadi kısalt" hipotezi **reddedildi**; vaadi yalnızca riskli siparişte uzatmak işe yarıyor | Geç teslimat %7,3 → %6,5 |
| F8 | Zamanında gelse bile çok satıcılı sepette kötü yorum | **%46,8** (tek kalemde %7,5) |
| F9 | Zamanında "teslim edildi" görünen siparişlerin kötü yorumlarının üçte biri "ürün eksik veya gelmedi" | **%31** |
| F10 | Müşterilerin yalnızca %2,2'si tekrar alışveriş yapıyor; teslimatın bu orana etkisi küçük | Fark 0,31 puan |

![Gecikme ve puan](charts/01_gecikme_ve_puan.png)

<table>
<tr>
<td><img src="charts/02_beklenti_etkisi.png" alt="Aynı sürede söz tutuldu mu"></td>
<td><img src="charts/05_anket_zamanlamasi.png" alt="Anket zamanlaması"></td>
</tr>
<tr>
<td><img src="charts/03_aylik_gecikme_kaynagi.png" alt="Aylık gecikme ve kaynağı"></td>
<td><img src="charts/06_satici_pareto.png" alt="Satıcı Pareto"></td>
</tr>
<tr>
<td><img src="charts/07_sepet_yapisi.png" alt="Sepet yapısı"></td>
<td><img src="charts/08_sikayet_temalari.png" alt="Şikâyet temaları"></td>
</tr>
</table>

## Reddedilen hipotez: "Teslim süresini kısa gösterelim"

Söz verilen süre (24,3 gün) gerçekleşen sürenin (12,6 gün) neredeyse iki katı. Bu yüzden "daha kısa bir süre gösterirsek satış artar" fikri cazip görünüyor. Bunu, **veri sızıntısı olmayan** ve her ay yeniden eğitilen bir quantile gradient boosting modeliyle, 81.604 sipariş üzerinde 8 farklı politikayla test ettim:

![ETA ödünleşimi](charts/09_eta_odunlesim.png)

**Sonuç:** Hiçbir politika vaadi kısaltıp geç teslimat oranını koruyamadı. Olist'in vaadi ortalamaya göre uzun görünüyor, ama teslim süresi dağılımının uzun kuyruğu yüzünden bu kadar uzun olması gerekiyor. **Sorun ortalamada değil, değişkenlikte.** Bu yüzden asıl kaldıraç vaat algoritması değil; satıcı SLA'sı ve kriz dönemi kargo kapasitesi.

## Öneriler ve etki

![Business case](charts/12_business_case.png)

| Öncelik | Aksiyon | Kanıt düzeyi | Önlenen kötü yorum / yıl |
|---|---|---|---:|
| 1 | Anketi teslimattan sonra gönder (ölçüm düzeltmesi: ölçülen puan 4,13 → 4,20) | Ölçüldü | — (ölçüm) |
| 2 | Zirve dönemi kargo kapasite planı (Black Friday 2018: ~5.300 sipariş/hafta) | Ölçüldü + varsayım | 228 |
| 3 | Satıcı kargoya teslim SLA programı (121 işaretli satıcı) | Ölçüldü + varsayım | 67 |
| 4 | Parçalı gönderim bilgilendirmesi ve paket bazlı takip | A/B testi (15 hafta) | 404 |
| 5 | Proaktif gecikme bildirimi | A/B testi (18 hafta) | 340 |
| 6 | Risk bazlı teslim tarihi | Simülasyon | 181 |

Kötü yorum etkileri, anket düzeltmesi **sonrası** ölçümle hesaplandı. Anket kuralı ilk adım olduğu için diğer aksiyonların etkisi yeni ölçümle görülecek. Bugünkü (ürün gelmeden verilen puanlarla şişmiş) farkı kullanmak etkiyi çifte sayardı.

**Neden ciro hedefi yok?** Geç teslimat alan müşterinin tekrar alım oranı yalnızca 0,31 puan düşük ve tekrar alım zaten yapısal olarak %1,3 civarında. Bu farkla hesaplanan ciro etkisi ihmal edilebilir düzeyde. Bu yüzden ciro iddiası yerine deneyim KPI'ları hedeflendi ve sadakat için ayrı bir girişim önerildi. Ayrıntı: [docs/01](docs/01_proje_tanimi_ve_business_case.md).

## Teslimatlar

| # | Doküman | İçerik |
|---|---|---|
| 01 | [Proje tanımı ve business case](docs/01_proje_tanimi_ve_business_case.md) | Problem, paydaşlar, RACI, SMART hedefler, kapsam, kanıt düzeyli business case, RAID |
| 02 | [Süreç analizi: AS-IS / TO-BE](docs/02_surec_analizi_as_is_to_be.md) | Kulvarlı süreç akışları, ölçülen adım süreleri, balık kılçığı, 5 neden, gap analizi, yol haritası |
| 03 | [Veri analizi ve bulgular](docs/03_veri_analizi_ve_bulgular.md) | Veri kalitesi skor kartı, 11 bulgu, istatistiksel testler, sınıflandırma doğrulaması, sınırlar |
| 04 | [BRD](docs/04_BRD_is_gereksinimleri.md) | 7 BR, 22 FR, 6 NFR, 4 karar tablosu, veri gereksinimleri, izlenebilirlik matrisi |
| 05 | [User story'ler ve UAT](docs/05_user_stories_ve_uat.md) | 6 epik, 13 story (Gherkin), DoR/DoD, 14 UAT senaryosu |
| 06 | [KPI sözlüğü](docs/06_KPI_sozlugu.md) | 12 KPI: formül, kaynak, bugünkü değer, hedef, sahip |
| 07 | [A/B test planı](docs/07_ab_test_plani.md) | 2 deney: hipotez, metrikler, koruma metrikleri, örneklem büyüklüğü ve süre; tekrar alımın neden birincil metrik olamayacağı |
| 08 | [Veri modeli ve sözlük](docs/08_veri_sozlugu.md) | ER diyagramı, analiz tablosu, temizlik kararları |
| 📄 | [Yönetici özeti](reports/yonetici_ozeti.md) | Tek sayfa: bulgular, öneriler, karar beklenen konular |

## Bu projede kullandığım yetkinlikler

| Yetkinlik (BABOK) | Projede nerede |
|---|---|
| İş analizi planlama, paydaş analizi | [docs/01](docs/01_proje_tanimi_ve_business_case.md): paydaş haritası, RACI |
| Strateji analizi | AS-IS/TO-BE, gap analizi, yol haritası ([docs/02](docs/02_surec_analizi_as_is_to_be.md)); kanıt düzeyli business case |
| Gereksinim analizi ve tasarım | BRD, karar tabloları, NFR ([docs/04](docs/04_BRD_is_gereksinimleri.md)); Gherkin story'ler ([docs/05](docs/05_user_stories_ve_uat.md)) |
| Gereksinim yaşam döngüsü | Bulgu → BR → FR → story → UAT → KPI izlenebilirliği (otomatik test edilir) |
| Çözüm değerlendirme | KPI sözlüğü, A/B test tasarımı ve güç analizi ([docs/07](docs/07_ab_test_plani.md)) |
| SQL | CTE, pencere fonksiyonları (`ROW_NUMBER`, `NTILE`, `RANK`, kümülatif `SUM OVER`), kohort, Pareto ([sql/](sql/)) |
| İstatistik | Risk oranı, Mantel–Haenszel, lojistik regresyon (Wald GA), Wilson aralığı, iki oran z-testi, Welch t-testi ([scripts/04](scripts/04_istatistik.py)) |
| Modelleme ve simülasyon | Sızıntısız quantile gradient boosting, politika simülasyonu ([scripts/06](scripts/06_teslim_tarihi_simulasyonu.py)); talep tahmini ve geriye dönük test ([scripts/07](scripts/07_talep_tahmini.py)) |
| Metin analizi | Kural tabanlı sınıflandırma, holdout ile doğruluk ölçümü ([scripts/03](scripts/03_yorum_temalari.py)) |
| Veri kalitesi | 13 kural, gizli veri kesintisinin tespiti ([scripts/01](scripts/01_load_and_dq.py)) |
| Görselleştirme | Renk körlüğü testinden geçmiş palet, tek eksen, mesajı başlıkta veren grafikler ([charts/](charts/)) |

---

## Teknik ayrıntılar

### Proje yapısı

```
├── indirdiklerim/
│   ├── KAYNAK_VE_GUVENLIK.md       # İndirilen verinin kaynağı, lisansı, SHA-1 ve virüs taraması kaydı
│   └── olist/                      # Ham CSV'ler (repoda yok, 00_download_data.py indirir)
├── sql/
│   ├── build/order_fact.sql        # Analizin tek kaynağı: sipariş başına 1 satır, tüm KPI tanımları
│   └── analysis/01–14_*.sql        # Her dosya bir iş sorusu
├── scripts/
│   ├── 00_download_data.py         # İndirme + SHA-1 bütünlük kontrolü
│   ├── 01_load_and_dq.py           # 13 DQ kuralı, temizlik, SQLite, analiz penceresi
│   ├── 02_run_sql.py               # sql/analysis → outputs/*.csv
│   ├── 03_yorum_temalari.py        # Şikâyet temaları + holdout doğrulaması
│   ├── 04_istatistik.py            # T1–T7 testleri, satıcı işaretleme
│   ├── 05_kohort.py                # Kohort matrisi
│   ├── 06_teslim_tarihi_simulasyonu.py  # ETA modeli ve 8 politika
│   ├── 07_talep_tahmini.py         # Haftalık tahmin, Black Friday
│   ├── 08_ab_test_tasarimi.py      # Örneklem büyüklüğü ve süre
│   ├── 09_business_case.py         # Kanıt düzeyli yıllık etki
│   └── 10_grafikler.py             # 12 grafik
├── data/manual/                    # Elle etiketlenmiş 60 yorum (doğrulama)
├── outputs/                        # Tüm sonuç tabloları (CSV)
├── charts/                         # Rapor grafikleri
├── docs/                           # 8 iş analizi dokümanı
├── reports/yonetici_ozeti.md
├── tests/test_pipeline.py          # Veri, bulgu, RTM ve doküman-rakam tutarlılık testleri
└── run_all.py                      # Tüm hattı tek komutla çalıştırır
```

### Çalıştırma

```bash
pip install -r requirements.txt
python run_all.py        # indirme + doğrulama → DQ → SQL → analizler → grafikler → testler (~2-3 dk)
python -m pytest -q      # yalnızca testler
```

`run_all.py` veriyi Olist'in resmi GitHub deposundan indirir ve her dosyanın SHA-1 değerini doğrular. Değer uyuşmazsa dosyayı siler ve durur. Testler veri kalitesini, bulguların hâlâ geçerli olduğunu, izlenebilirlik matrisinin tamlığını ve **README ile dokümanlardaki rakamların güncel çıktılarla aynı olduğunu** kontrol eder.

### Veri

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Olist, CC BY-NC-SA 4.0). Gerçek, anonimleştirilmiş sipariş verisi; yorum metinlerindeki şirket adları veri sahibi tarafından Game of Thrones ailelerinin adlarıyla değiştirilmiştir. Kaynak, lisans ve güvenlik kontrolleri: [indirdiklerim/KAYNAK_VE_GUVENLIK.md](indirdiklerim/KAYNAK_VE_GUVENLIK.md).

### Lisans

Veri, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) lisanslı Olist veri setinden türetilmiştir. Bu repodaki veri türevleri (`outputs/`, `charts/`, `data/manual/`, örnek yorum metinleri dahil) aynı lisansla, ticari olmayan amaçla ve kaynak gösterilerek paylaşılır. Kaynak: Olist, *Brazilian E-Commerce Public Dataset*.

### Sınırlamalar

- Gözlemsel veri: Nedensellik, tabakalı analiz ve regresyonla desteklendi ama deney yerine geçmez. Davranış varsayımları A/B testine bağlandı.
- Dönüşüm, çağrı merkezi ve paket bazlı kargo verisi yok. Etki paraya çevrilemedi.
- ETA simülasyonu gerçek teslim tarihlerini sabit tutar ve yalnızca vaadi değiştirir.
- Black Friday katsayısı tek bir yıla dayanıyor.
- 8+ gün geciken siparişlerin ürün geldikten sonra nasıl puanlanacağı veride yok. Bu yüzden kötü yorum etkileri, bu bilinmezliği tek parametreyle taşıyan tutarlı senaryolarla verildi (nihai oran her senaryoda %10,1–10,2).
