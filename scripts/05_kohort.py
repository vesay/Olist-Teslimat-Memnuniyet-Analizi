"""
Adım 5: Kohort (ilk alışveriş ayı) bazlı elde tutma tablosu ve özet göstergeler.

Girdi:  outputs/13_kohort_retention.csv (SQL, uzun format)
Çıktı:  outputs/kohort_matrisi.csv   kohort × ay farkı (M1..M12) tekrar alım oranı
        outputs/kohort_ozet.csv      M1/M3/M6 ortalamaları, kümülatif tekrar alım, yorum

Not: Son kohortların gözlem süresi kısa olduğu için her hücre yalnızca gözlemlenebiliyorsa doldurulur
(ör. 2018-06 kohortu için M3 = 2018-09 → veri dışında → boş). Son ay (2018-08) kısmi olduğu için ay farkı
hesabında dahil edilmez.

Çalıştırma:  python scripts/05_kohort.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import connect, load, save  # noqa: E402



def main() -> None:
    with connect() as conn:
        end = pd.Timestamp(conn.execute("SELECT window_end FROM analysis_window").fetchone()[0])
    # Bir ay farkı ancak o ayın tamamı gözlenebiliyorsa sayılır (son ay kısmi olabilir)
    last_full = end.to_period("M") if (end + pd.Timedelta(days=1)).day == 1 else end.to_period("M") - 1
    k = load("13_kohort_retention")
    k = k[k.month_offset >= 1]
    mat = k.pivot(index="cohort", columns="month_offset", values="retention")
    sizes = load("13_kohort_retention").query("month_offset == 0").set_index("cohort").cohort_size
    mat = mat.reindex(sizes.index).reindex(columns=range(1, 13))
    # Gözlemlenemeyen hücreleri boş bırak, gözlemlenebilir ama aktivite yoksa 0
    for cohort in mat.index:
        horizon = (last_full - pd.Period(cohort, "M")).n
        for m in mat.columns:
            if m > horizon:
                mat.loc[cohort, m] = None
            elif pd.isna(mat.loc[cohort, m]):
                mat.loc[cohort, m] = 0.0
    mat.columns = [f"M{c}" for c in mat.columns]
    mat.insert(0, "cohort_size", sizes)
    save(mat.reset_index(), "kohort_matrisi")

    with connect() as conn:
        c = pd.read_sql_query(
            """WITH d AS (SELECT DISTINCT customer_unique_id, date(purchase_ts) AS day
                          FROM order_fact WHERE in_window = 1 AND order_status NOT IN ('canceled','unavailable'))
               SELECT COUNT(*) AS customers, SUM(n_days > 1) AS repeat_customers,
                      ROUND(AVG(n_days > 1), 4) AS repeat_share_ever,
                      ROUND(AVG(n_days), 4) AS avg_purchase_days
               FROM (SELECT customer_unique_id, COUNT(*) AS n_days FROM d GROUP BY customer_unique_id)""",
            conn).iloc[0]
    summary = pd.DataFrame([{
        "customers": int(c.customers),
        "repeat_customers_ever": int(c.repeat_customers),
        "repeat_share_ever": c.repeat_share_ever,
        "avg_purchase_days_per_customer": c.avg_purchase_days,
        "avg_M1_retention": round(mat["M1"].mean(), 5),
        "avg_M3_retention": round(mat["M3"].mean(), 5),
        "avg_M6_retention": round(mat["M6"].mean(), 5),
        "max_M1_retention": round(mat["M1"].max(), 5),
        "cohorts": len(mat),
    }])
    save(summary, "kohort_ozet")
    print(summary.T.to_string(header=False))
    print((mat.iloc[:, :7] * 100).round(2).to_string())


if __name__ == "__main__":
    main()
