# 08 · Veri Modeli ve Veri Sözlüğü

## 1. Kaynak tablolar (Olist)

```mermaid
erDiagram
    customers ||--o{ orders : "verir"
    orders ||--|{ order_items : "içerir"
    orders ||--o{ payments : "ödenir"
    orders ||--o| reviews : "değerlendirilir"
    products ||--o{ order_items : "satılır"
    sellers ||--o{ order_items : "gönderir"
    orders ||--|| order_fact : "1 satır"
```

| Tablo | Satır | Anahtar | İçerik |
|---|---:|---|---|
| orders | 99.441 | order_id | Sipariş durumu ve 5 zaman damgası (satın alma, onay, kargoya veriş, teslim, söz verilen tarih) |
| order_items | 112.650 | order_id + order_item_id | Kalem: ürün, satıcı, fiyat, kargo ücreti, **son kargoya teslim tarihi** |
| payments | 103.886 | order_id + payment_sequential | Ödeme tipi, taksit, tutar |
| reviews | 98.673 | order_id (tekilleştirildi) | Puan (1–5), yorum metni, yorumun oluşturulma zamanı |
| customers | 99.441 | customer_id | `customer_unique_id` (gerçek müşteri), eyalet, şehir |
| sellers | 3.095 | seller_id | Satıcı eyaleti, şehri |
| products | 32.951 | product_id | Kategori (İngilizce), ağırlık, boyutlar, fotoğraf sayısı |

**Önemli tuzak:** `customer_id` sipariş başına üretilir. Aynı kişi her siparişte yeni bir `customer_id` alır. Tekrar alım analizinde **`customer_unique_id`** kullanılmalıdır. `customer_id` kullanılsaydı tekrar alım oranı %0 çıkardı.

## 2. order_fact (analiz tablosu, sipariş başına 1 satır)

| Sütun | Tip | Tanım |
|---|---|---|
| order_id | metin | Sipariş kimliği |
| customer_unique_id | metin | Gerçek müşteri |
| customer_state / seller_state | metin | Müşteri ve ana satıcı eyaleti |
| order_status | metin | delivered, shipped, canceled, unavailable, invoiced, processing, created, approved |
| purchase_ts, approved_ts, carrier_ts, delivered_ts | zaman | Süreç zaman damgaları |
| estimated_date | tarih | Müşteriye söz verilen teslim tarihi |
| n_items / n_sellers | tam sayı | Kalem ve farklı satıcı sayısı |
| main_seller_id | metin | Siparişte en yüksek tutarlı satıcı (çok satıcılı siparişler %1,3) |
| main_category | metin | Ana satıcının kalemindeki kategori |
| items_value / freight_value | ondalık | Ürün tutarı (ciro) / kargo ücreti, BRL |
| payment_value, payment_type, installments | | Ödeme özeti |
| shipping_limit_ts | zaman | Siparişteki en geç "son kargoya teslim" tarihi |
| delivery_days | ondalık | teslim − satın alma (gün) |
| promised_days | ondalık | söz verilen tarih − satın alma günü |
| delay_days | ondalık | teslim günü − söz verilen tarih (> 0 geç) |
| **is_late** | 0/1 | teslim günü > söz verilen tarih |
| **seller_late_handoff** | 0/1 | kargoya veriş > son kargoya teslim tarihi |
| seller_handling_days | ondalık | kargoya veriş − onay |
| carrier_transit_days | ondalık | teslim − kargoya veriş |
| seq_issue | 0/1 | zaman sırası tutarsız (DQ-08) |
| **is_valid_delivery** | 0/1 | teslim edildi + teslim tarihi dolu + seq_issue = 0 |
| review_score, review_comment, review_created_ts | | Tekilleştirilmiş yorum |
| **review_before_delivery** | 0/1 | yorum günü < teslim günü |
| **in_window** | 0/1 | satın alma tarihi analiz penceresinde (01.01.2017 – 22.08.2018) |

## 3. Temizlik kararları ve gerekçeleri

| Karar | Gerekçe | Etkilenen |
|---|---|---|
| Hiçbir satır silinmez, işaretlenir | Denetlenebilirlik: kim neyi neden hariç tuttu, görülebilsin | — |
| Siparişte birden fazla yorum varsa en son yanıtlanan tutulur | Sipariş başına 1 puan; en güncel görüş | 547 sipariş |
| Pencere: 2017-01 ile 2018-08-22 arası | 2016 ayları ve Eylül–Ekim 2018 hacmi medyan ayın %10'u altında (DQ-12). 22.08.2018 sonrası veri çekimi kesik (DQ-13). | 864 sipariş |
| Çok satıcılı siparişte "ana satıcı" = en yüksek tutar | Satıcı karnesinde siparişi tek satıcıya bağlamak için | siparişlerin ~%1,3'ü |
| Kategorisi boş ürün → "unknown"; çevirisi yok → Portekizce ad | Kategori analizinde kayıp olmasın | 610 + 13 ürün |
| Ciro = kalem fiyatı toplamı (kargo hariç) | Ödeme tutarı taksit faizi ve kupon içeriyor (DQ-10) | — |
| Geç = gün bazında karşılaştırma | Söz verilen tarihte saat bilgisi yok | — |

## 4. Elle hazırlanan veri

| Dosya | İçerik |
|---|---|
| `data/manual/yorum_holdout_etiketleri.csv` | Yorum sınıflandırmasını doğrulamak için elle etiketlenmiş 60 yorum (holdout) |
