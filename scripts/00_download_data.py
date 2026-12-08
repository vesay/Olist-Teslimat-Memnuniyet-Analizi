"""
Adım 0: Olist ham verisini indirir ve bütünlüğünü doğrular.

- Hedef klasör: indirdiklerim/olist/  (projede dışarıdan gelen her şey bu klasörde durur)
- Kaynak: Olist'in resmi GitHub deposu (Kaggle'daki "Brazilian E-Commerce Public Dataset by Olist" ile aynı dosyalar)
- Lisans: CC BY-NC-SA 4.0
- Güvenlik: Her dosyanın git blob SHA-1 değeri aşağıdaki beklenen değerle karşılaştırılır.
  Uyuşmayan dosya silinir ve betik durur. Kontrollerin kaydı: indirdiklerim/KAYNAK_VE_GUVENLIK.md

Çalıştırma:  python scripts/00_download_data.py
"""
import hashlib
from pathlib import Path
from urllib.request import urlretrieve

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "indirdiklerim" / "olist"
BASE = "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/"

# git blob SHA-1 (GitHub API'nin bildirdiği değer, 22.11.2026'da doğrulandı)
EXPECTED_SHA1 = {
    "olist_customers_dataset.csv": "247b44f6c4836b354fb90b89f0fb8927a670fa38",
    "olist_order_items_dataset.csv": "469094c4785f82d594796efe376fd18fdd1596b4",
    "olist_order_payments_dataset.csv": "663679bc7a2911b806ef30ef1852f25b502005b2",
    "olist_order_reviews_dataset.csv": "2c32975b59dfa8335963fd4e94e3bebd60bd16f6",
    "olist_orders_dataset.csv": "8133513ba3bcf576837c47aedd7fd81c5bb110fc",
    "olist_products_dataset.csv": "e5bd67eb7de63126b6b92aded29221303b124ed0",
    "olist_sellers_dataset.csv": "173500dec733fff76e2d4ca9eaee8995c481ea34",
    "product_category_name_translation.csv": "316c88942fc31f7a22a6233a125e5dafea2af5d7",
}


def git_blob_sha1(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for name, expected in EXPECTED_SHA1.items():
        target = RAW / name
        if not target.exists():
            print(f"  indiriliyor  {name} ...")
            urlretrieve(BASE + name, target)
        actual = git_blob_sha1(target)
        if actual != expected:
            target.unlink()
            raise SystemExit(f"BÜTÜNLÜK HATASI: {name} beklenen SHA-1 ile uyuşmuyor, dosya silindi.")
        print(f"  doğrulandı   {name}")
    print("Ham veri hazır ve doğrulandı:", RAW.relative_to(ROOT))


if __name__ == "__main__":
    main()
