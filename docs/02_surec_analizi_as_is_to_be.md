# 02 · Süreç Analizi: AS-IS ve TO-BE

Kapsam: **Siparişten yoruma** süreç (sipariş → satıcı hazırlığı → kargo → teslim → anket). Süreç adımları ve süreleri veriden ölçüldü (`order_fact`: onay, kargoya veriş, teslim, yorum zaman damgaları).

## 1. AS-IS süreç

```mermaid
flowchart LR
    subgraph Müşteri
        A([Sipariş verir]) --> B[Ödeme sayfasında<br/>teslim tarihi görür<br/>ort. 24,3 gün]
        K[Ürünü teslim alır] --> M[Anket gelir<br/>puan verir]
        L[Ürün gelmeden<br/>anket gelir] --> M2[Ürünü almadan<br/>puan verir ⚠]
    end
    subgraph Platform
        B --> C[Ödeme onayı]
        C --> D{Söz verilen tarih<br/>sabit hesaplanır ⚠}
        H{Söz verilen tarih<br/>geldi mi?} -->|Teslim edildi| I[Teslimattan 1 gün<br/>sonra anket]
        H -->|Henüz gelmedi ⚠| J[Söz verilen tarihte<br/>anket]
    end
    subgraph Satıcı
        D --> E[Ürünü hazırlar<br/>ort. 2,8 gün]
        E --> F{Son kargoya<br/>teslim tarihi?}
        F -->|%91 zamanında| G[Kargoya verir]
        F -->|%9 geç ⚠| G
    end
    subgraph Kargo
        G --> G2[Taşır<br/>normal: 7,7 gün<br/>kriz: 13,2 gün ⚠]
        G2 --> G3[Paketleri ayrı ayrı<br/>teslim eder ⚠]
    end
    G3 --> K
    G3 --> H
    I --> M
    J --> L
```

### Ölçülen adım performansı

| Adım | Ortalama | Varyasyon / sorun | Kaynak |
|---|---|---|---|
| Satıcının kargoya vermesi | 2,8 gün | %9 son tarihi kaçırıyor; kaçıranlarda ortalama 9,1 gün | `05_gecikme_kok_neden` |
| Kargoda geçen süre | 9,4 gün | Normal 7,7 gün → Şubat–Mart 2018'de 13,2 gün; RJ'ye 20,7 gün | `06_kargo_krizi` |
| Uçtan uca teslim | 12,6 gün | Söz verilen ortalama 24,3 gün; %6,8 yine de geç | `01_kpi_ozet` |
| Anket | Teslimattan 1,1 gün sonra | Geç siparişte söz verilen tarihte → %74,5'i ürün gelmeden | `08_anket_zamanlamasi` |

### Ağrı noktaları

| # | Ağrı noktası | Kanıt | Etkilenen |
|---|---|---|---|
| P1 | Söz verilen tarih sabit; kargo krizinde uzamıyor | Kriz aylarında vaat 23,9 gün (normal 23,2), geç oranı %16,6 | Müşteri |
| P2 | Satıcı kargoya geç verince kimse fark etmiyor | Geç verişlerin %47'si 121 satıcıda; bu satıcılara uyarı veya yaptırım yok | Müşteri, satıcı puanı |
| P3 | Geç kalan sipariş için müşteri bilgilendirilmiyor | Geç siparişlerin kötü yorumlarının %57'si "ürün hiç gelmedi" | Müşteri, çağrı merkezi |
| P4 | Anket teslimattan önce gidiyor | Geç siparişlerin %74,5'inde puan ürün gelmeden veriliyor (1,84 vs 3,52) | Satıcı, ölçüm |
| P5 | Çok kalemli siparişler habersiz parçalı geliyor | Zamanında gelse bile çok satıcılı sepette %47 kötü yorum | Müşteri |
| P6 | Zirve dönemine hazırlık yok | Black Friday haftası 2,8 kat hacim → geç oranı %4 → %12,4 | Müşteri, kargo |

## 2. Kök neden analizi

### Balık kılçığı (geç ve eksik teslimat → kötü yorum)

```mermaid
flowchart LR
    S[Satıcı<br/>• Kargoya geç veriş %9<br/>• 121 satıcıda yoğunlaşma<br/>• SLA ve görünürlük yok] --> X
    K[Kargo<br/>• Kriz aylarında +%70 süre<br/>• Zirve kapasitesi planlanmıyor<br/>• RJ / BA / CE rotaları yavaş] --> X
    P[Platform kuralları<br/>• Sabit teslim vaadi<br/>• Anket söz verilen tarihte<br/>• Parçalı gönderim bilgisi yok] --> X
    M[Ölçüm<br/>• Ürün gelmeden puan<br/>• Satıcı puanı bozuk<br/>• Teslim kaydı ≠ deneyim] --> X
    X((Geç / eksik teslimat<br/>→ kötü yorum<br/>%14,7))
```

### 5 Neden: "Şubat–Mart 2018'de Rio de Janeiro siparişlerinin %34'ü neden geç kaldı?"

1. **Neden geç kaldı?** Kargoda geçen süre normalin iki katından fazla uzadı (8,9 → 20,7 gün).
2. **Neden müşteriye söylenen tarih tutmadı?** Söz verilen tarih kargo koşullarından bağımsız ve sabit hesaplanıyor (26,9 gün; normal aylarda da 26,9).
3. **Neden sabit?** Vaat, geçmiş ortalamaya göre bir kez belirlenmiş. Güncel teslimat verisiyle beslenmiyor.
4. **Neden güncel veri kullanılmıyor?** Teslimat süresini izleyen bir operasyon göstergesi ve eşiği yok. Kriz, ancak şikâyetler arttığında fark ediliyor.
5. **Neden gösterge yok?** Teslimat performansının sahibi tanımlı değil (lojistik mi, ürün mü?). → **Kök neden:** Teslimat vaadinin ve teslimat süresi izlemesinin bir sahibi ve kuralı yok.

## 3. TO-BE süreç

Tasarım ilkeleri:
1. **Söz, risk gördüğünde uzar:** Vaat, satıcı geçmişi ve güncel kargo sinyaliyle hesaplanır. Yalnızca risk varken uzatılır (F7).
2. **Sorun müşteriden önce görülür:** Kargoya geç veriş ve yolda gecikme anında tespit edilir. Müşteri ve satıcı bilgilendirilir.
3. **Ölçüm deneyimi yansıtır:** Anket teslimattan sonra gider. Teslim edilmemiş sipariş satıcı puanına girmez.
4. **Paket görünür olur:** Çok kalemli siparişte her paket ayrı takip edilir. Sipariş ancak tüm paketler teslim edilince "teslim edildi" sayılır.

```mermaid
flowchart LR
    subgraph Müşteri
        A([Sipariş verir]) --> B[Risk bazlı teslim tarihi görür<br/>çok kalemli ise 'ayrı paketler' notu]
        N[Gecikme bildirimi:<br/>yeni tarih + özür]
        K[Tüm paketleri teslim alır] --> M[Teslimattan sonra<br/>anket, puan verir]
    end
    subgraph Platform
        B --> D[ETA servisi: max mevcut, model P85]
        D --> W{Satıcı son kargoya<br/>teslim tarihine<br/>24 saat kala?}
        W -->|Hazır değil| W2[Satıcıya uyarı<br/>SLA sayacı]
        R{Model yeni tahmini<br/>> söz verilen tarih?} -->|Evet| N
        T[Teslim edildi = tüm paketler] --> M
        Z[Haftalık satıcı karnesi<br/>Wilson kuralı ile işaret]
        C[Kapasite göstergesi:<br/>haftalık hacim, kargo süresi] -->|Eşik aşıldı| C2[Lojistik alarmı<br/>ek kargo kapasitesi]
    end
    subgraph Satıcı
        W --> E[Hazırlar, kargoya verir]
        W2 --> E
        E --> Z
    end
    subgraph Kargo
        E --> G[Taşır, paket bazlı<br/>tarama gönderir]
        G --> R
        G --> T
        G --> C
    end
    T --> K
```

## 4. Gap analizi

| Alan | AS-IS | TO-BE | Gap | Gereksinim |
|---|---|---|---|---|
| Teslim vaadi | Sabit, ortalamaya dayalı | Risk bazlı, günlük güncellenen | ETA servisi, model bakımı | BR-02 |
| Satıcı SLA | Ölçülmüyor | Uyarı, karne, kademeli yaptırım | Kural motoru, karne ekranı | BR-01 |
| Gecikme iletişimi | Yok | Proaktif bildirim | Tetikleyici + şablon + A/B | BR-03 |
| Anket | Söz verilen tarihte | Teslimattan sonra (tüm paketler) | Tetikleyici kuralı değişikliği | BR-04 |
| Kapasite | Reaktif | Haftalık tahmin + alarm eşiği | Gösterge ve eşik, kargo anlaşması | BR-05 |
| Parçalı gönderim | "Teslim edildi" = ilk paket | Paket bazlı durum + bilgilendirme | Veri modeli: paket tablosu | BR-06 |

## 5. Yol haritası

```mermaid
gantt
    dateFormat  YYYY-MM-DD
    title Uygulama yol haritası (12 hafta + Black Friday)
    section Hızlı kazanımlar
    BR-04 Anket teslimattan sonra          :a1, 2018-09-03, 3w
    BR-01 Satıcı karnesi ve uyarı          :a2, 2018-09-03, 5w
    section Deneyler
    E1 Proaktif gecikme bildirimi (A/B)    :b1, 2018-09-24, 18w
    E2 Parçalı gönderim bilgilendirmesi    :b2, 2018-10-08, 15w
    section Yapısal
    BR-05 Kapasite göstergesi + kargo anlaşması :c1, 2018-09-10, 6w
    BR-02 Risk bazlı ETA (pilot → tam)     :c2, 2018-10-01, 8w
    BR-06 Paket bazlı takip                :c3, 2018-10-15, 10w
    section Zirve
    Black Friday hazırlık ve izleme       :crit, d1, 2018-11-05, 4w
```

**Sıralama mantığı:** BR-04 (anket kuralı) bir konfigürasyon değişikliği ve ölçümü hemen düzeltiyor. Diğer iyileştirmelerin etkisi bu düzeltilmiş ölçümle ölçüleceği için **önce yapılmalı.** BR-05, Black Friday'den (23.11.2018) önce tamamlanmak zorunda. E1 ve E2'nin süreleri docs/07'deki örneklem hesabından geliyor ve ikisi de BR-04 tamamlandıktan sonra başlıyor (ölçüm önkoşulu).
