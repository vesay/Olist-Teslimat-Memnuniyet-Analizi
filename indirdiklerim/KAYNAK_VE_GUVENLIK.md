# İndirilen Dosyalar: Kaynak ve Güvenlik Kaydı

Bu klasör projede dışarıdan indirilen **tüm** dosyaları içerir. Proje kodu bu klasördeki dosyaları yalnızca **okur**; buradan hiçbir şey çalıştırılmaz.

## olist/ (8 CSV dosyası, ~64 MB)

| Bilgi | Değer |
|---|---|
| Veri seti | Brazilian E-Commerce Public Dataset by Olist |
| Kaynak | Olist'in resmi GitHub deposu: `github.com/olist/work-at-olist-data` → `datasets/` (Kaggle'daki `olistbr/brazilian-ecommerce` ile aynı dosyalar) |
| Lisans | CC BY-NC-SA 4.0 (ticari olmayan kullanım, kaynak gösterilerek, aynı lisansla paylaşım) |
| İndirme tarihi | 22.11.2026 |
| Not | Coğrafi konum dosyası (`olist_geolocation_dataset.csv`, 61 MB) analizde gerekmediği için indirilmedi; eyalet bilgisi müşteri ve satıcı tablolarında mevcut. |

### Yapılan güvenlik kontrolleri

| # | Kontrol | Sonuç |
|---|---|---|
| 1 | **Dosya türü** (`file` komutu): hepsi düz metin CSV mi? | ✅ 8/8 düz metin (ASCII / UTF-8). Çalıştırılabilir dosya, makro, arşiv yok |
| 2 | **İkili içerik** (null byte taraması) | ✅ 8/8 dosyada 0 null byte |
| 3 | **Bütünlük**: dosyaların git blob SHA-1 değeri, GitHub API'nin bildirdiği değerle aynı mı? (yolda değiştirilmediğinin kanıtı) | ✅ 8/8 bire bir aynı (`git hash-object --no-filters`) |
| 4 | **Antivirüs**: Windows Defender özel tarama (`MpCmdRun -Scan -ScanType 3`), imzalar 22.11.2026 güncel, gerçek zamanlı koruma açık | ✅ "found no threats" |

### SHA-1 (git blob) değerleri

| Dosya | SHA-1 |
|---|---|
| olist_customers_dataset.csv | `247b44f6c4836b354fb90b89f0fb8927a670fa38` |
| olist_order_items_dataset.csv | `469094c4785f82d594796efe376fd18fdd1596b4` |
| olist_order_payments_dataset.csv | `663679bc7a2911b806ef30ef1852f25b502005b2` |
| olist_order_reviews_dataset.csv | `2c32975b59dfa8335963fd4e94e3bebd60bd16f6` |
| olist_orders_dataset.csv | `8133513ba3bcf576837c47aedd7fd81c5bb110fc` |
| olist_products_dataset.csv | `e5bd67eb7de63126b6b92aded29221303b124ed0` |
| olist_sellers_dataset.csv | `173500dec733fff76e2d4ca9eaee8995c481ea34` |
| product_category_name_translation.csv | `316c88942fc31f7a22a6233a125e5dafea2af5d7` |

`scripts/00_download_data.py` dosyaları yeniden indirdiğinde her birinin SHA-1 değerini otomatik olarak GitHub'daki değerle karşılaştırır; uyuşmazsa dosyayı siler ve durur.
