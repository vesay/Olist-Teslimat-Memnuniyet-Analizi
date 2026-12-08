"""
Adım 2: sql/analysis/ klasöründeki tüm sorguları sırayla çalıştırır ve sonuçları outputs/ klasörüne CSV olarak yazar.

Her .sql dosyası tek bir iş sorusuna cevap verir; dosya adı çıktının adıdır
(ör. sql/analysis/03_gecikme_ve_puan.sql → outputs/03_gecikme_ve_puan.csv).

Çalıştırma:  python scripts/02_run_sql.py
"""
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUT, ROOT, SQL_DIR, connect, save  # noqa: E402


def main() -> None:
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 20)
    with connect() as conn:
        for path in sorted((SQL_DIR / "analysis").glob("*.sql")):
            t0 = time.time()
            df = pd.read_sql_query(path.read_text(encoding="utf-8"), conn)
            save(df, path.stem)
            print(f"\n=== {path.stem}  ({len(df)} satır, {time.time() - t0:.1f} sn) ===")
            print(df.head(25).to_string(index=False))
    print(f"\nSonuçlar '{OUT.relative_to(ROOT)}/' klasörüne yazıldı.")


if __name__ == "__main__":
    main()
