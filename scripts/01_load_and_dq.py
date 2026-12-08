"""
Adım 1: Ham CSV'leri okur → veri kalitesi (DQ) kurallarını çalıştırır → temizler → SQLite'a yükler
→ analiz penceresini belirler → order_fact tablosunu kurar.

Çıktılar
  data/olist.db                  SQLite veritabanı (repoda yok, her çalıştırmada yeniden üretilir)
  outputs/dq_scorecard.csv       12 kural: kontrol edilen kayıt, sorunlu kayıt, oran, alınan aksiyon
  outputs/monthly_order_volume.csv  analiz penceresinin dayanağı

Temizlik kararları (gerekçeleri docs/veri_sozlugu.md içinde):
  - Aynı siparişe ait birden fazla yorum varsa en son yanıtlanan yorum tutulur (sipariş başına 1 puan).
  - İngilizce karşılığı olmayan kategoriler Portekizce adıyla, kategorisi boş ürünler 'unknown' ile tutulur.
  - Sipariş hacmi medyan ayın %10'undan az olan aylar (veri toplama başı/sonu) analiz penceresi dışında bırakılır.
  - Hiçbir satır silinmez; sorunlu kayıtlar işaretlenir. Analizler pencere ve durum filtresiyle çalışır.

Çalıştırma:  python scripts/01_load_and_dq.py
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DB_PATH, RAW, SQL_DIR, save  # noqa: E402

TS_COLS = {
    "orders": ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
               "order_delivered_customer_date", "order_estimated_delivery_date"],
    "order_items": ["shipping_limit_date"],
    "reviews": ["review_creation_date", "review_answer_timestamp"],
}


def read_raw() -> dict[str, pd.DataFrame]:
    if not RAW.exists():
        raise SystemExit("Ham veri yok. Önce: python scripts/00_download_data.py")
    f = lambda n: RAW / f"olist_{n}_dataset.csv"  # noqa: E731
    t = {
        "orders": pd.read_csv(f("orders")),
        "order_items": pd.read_csv(f("order_items")),
        "payments": pd.read_csv(f("order_payments")),
        "reviews": pd.read_csv(f("order_reviews")),
        "customers": pd.read_csv(f("customers"), dtype={"customer_zip_code_prefix": str}),
        "sellers": pd.read_csv(f("sellers"), dtype={"seller_zip_code_prefix": str}),
        "products": pd.read_csv(f("products")),
        "category_translation": pd.read_csv(RAW / "product_category_name_translation.csv", encoding="utf-8-sig"),
    }
    for table, cols in TS_COLS.items():
        for c in cols:
            t[table][c] = pd.to_datetime(t[table][c], errors="coerce")
    return t


def run_dq(t: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, dict]:
    o, oi, pay, rev = t["orders"], t["order_items"], t["payments"], t["reviews"]
    prod, cust, sel, tr = t["products"], t["customers"], t["sellers"], t["category_translation"]
    rules = []

    def rule(rid, table, desc, kind, checked, issues, action):
        rules.append(dict(dq_rule_id=rid, table=table, rule=desc, check_type=kind,
                          records_checked=int(checked), issues=int(issues),
                          issue_rate=round(issues / checked, 5) if checked else 0.0, action=action))

    # --- Bütünlük (tekillik ve ilişki) ---
    rule("DQ-01", "orders", "order_id tekil olmalı", "Tekillik",
         len(o), o.order_id.duplicated().sum(), "Kontrol: sorun yok")
    rule("DQ-02", "orders→customers", "Her siparişin müşterisi customers tablosunda olmalı", "İlişki (FK)",
         len(o), (~o.customer_id.isin(cust.customer_id)).sum(), "Kontrol: sorun yok")
    fk_bad = (~oi.product_id.isin(prod.product_id)).sum() + (~oi.seller_id.isin(sel.seller_id)).sum() \
        + (~oi.order_id.isin(o.order_id)).sum()
    rule("DQ-03", "order_items", "Kalemin siparişi, ürünü ve satıcısı mevcut olmalı", "İlişki (FK)",
         len(oi), fk_bad, "Kontrol: sorun yok")

    # --- Tamlık ---
    delivered = o.order_status == "delivered"
    rule("DQ-04", "orders", "'delivered' durumundaki siparişin teslim tarihi dolu olmalı", "Tamlık",
         delivered.sum(), (delivered & o.order_delivered_customer_date.isna()).sum(),
         "Teslimat metriklerinden hariç (is_late = NULL)")
    rule("DQ-05", "payments", "Her siparişin en az bir ödeme kaydı olmalı", "Tamlık",
         len(o), (~o.order_id.isin(pay.order_id)).sum(), "Ödeme tutarı NULL; ciro kalemlerden hesaplanır")
    no_cat = prod.product_category_name.isna()
    rule("DQ-06", "products", "Ürünün kategorisi dolu olmalı", "Tamlık",
         len(prod), no_cat.sum(), "Kategori = 'unknown'")
    untranslated = prod.product_category_name.notna() & ~prod.product_category_name.isin(tr.product_category_name)
    rule("DQ-07", "products", "Kategorinin İngilizce karşılığı çeviri tablosunda olmalı", "Referans",
         prod.product_category_name.notna().sum(), untranslated.sum(), "Portekizce adı kullanılır")

    # --- Tutarlılık (zaman sırası) ---
    seq_bad = (
        (o.order_approved_at < o.order_purchase_timestamp)
        | (o.order_delivered_carrier_date < o.order_purchase_timestamp)
        | (o.order_delivered_customer_date < o.order_delivered_carrier_date)
    )
    rule("DQ-08", "orders", "Zaman sırası: satın alma ≤ onay, satın alma ≤ kargoya veriliş ≤ teslim", "Tutarlılık",
         len(o), seq_bad.sum(), "İşaretlenir (seq_issue=1); süre analizlerinde hariç")
    canceled_but_delivered = o.order_status.isin(["canceled", "unavailable"]) & o.order_delivered_customer_date.notna()
    rule("DQ-09", "orders", "İptal/temin edilemedi durumundaki siparişin teslim tarihi olmamalı", "Tutarlılık",
         o.order_status.isin(["canceled", "unavailable"]).sum(), canceled_but_delivered.sum(),
         "Durum esas alınır; teslimat analizine girmez")

    items_total = oi.groupby("order_id")[["price", "freight_value"]].sum().sum(axis=1)
    pay_total = pay.groupby("order_id").payment_value.sum()
    both = pd.concat([items_total.rename("items"), pay_total.rename("paid")], axis=1, join="inner")
    rule("DQ-10", "payments↔order_items", "Ödenen tutar ile kalem+kargo toplamı farkı ≤ 1 BRL olmalı", "Tutarlılık",
         len(both), ((both["paid"] - both["items"]).abs() > 1).sum(),
         "Fark taksit faizi/kupondan kaynaklanır; ciro olarak kalem tutarı kullanılır")

    # --- Mükerrerlik ---
    dup_rev = rev.order_id.duplicated(keep=False)
    rule("DQ-11", "reviews", "Sipariş başına en fazla 1 yorum olmalı", "Mükerrerlik",
         rev.order_id.nunique(), rev.loc[dup_rev, "order_id"].nunique(),
         "En son yanıtlanan yorum tutulur")

    # --- Kapsam (eksik aylar) ---
    monthly = o.groupby(o.order_purchase_timestamp.dt.to_period("M")).size()
    full_range = pd.period_range(monthly.index.min(), monthly.index.max(), freq="M")
    monthly = monthly.reindex(full_range, fill_value=0)
    threshold = 0.10 * monthly.median()
    good = monthly >= threshold
    # En uzun kesintisiz "yeterli hacim" dönemi = analiz penceresi
    best, cur = (None, 0), (None, 0)
    for p, ok in good.items():
        cur = (cur[0] or p, cur[1] + 1) if ok else (None, 0)
        if cur[1] > best[1]:
            best = cur
    win_start = best[0]
    win_end = win_start + best[1] - 1
    outside_m = o.order_purchase_timestamp.dt.to_period("M").pipe(lambda s: (s < win_start) | (s > win_end))
    rule("DQ-12", "orders", f"Ay hacmi medyan ayın %10'u altındaysa ay eksik kabul edilir "
         f"(aylar: {win_start}–{win_end})", "Kapsam",
         len(o), outside_m.sum(), "Pencere dışı siparişler in_window=0 ile işaretlenir")

    # --- Kapsam (veri çekim kesintisi): son ayda günlük hacim çöküyor mu? ---
    # Günlük hacim, önceki 28 günün medyanının %60'ının altına düşüp bir daha toparlanmıyorsa
    # o günden itibaren veri eksik çekilmiştir (gerçek talep düşüşü değil).
    day = o.order_purchase_timestamp.dt.normalize()
    daily = day[(day >= win_start.start_time) & (day <= win_end.end_time)].value_counts().sort_index()
    daily = daily.reindex(pd.date_range(daily.index.min(), daily.index.max(), freq="D"), fill_value=0)
    ratio = daily / daily.shift(1).rolling(28).median()
    low = ratio < 0.60
    # sondan geriye: kesintisiz "düşük" günlerin başladığı ilk gün
    cut = None
    for dte in reversed(daily.index):
        if low[dte]:
            cut = dte
        else:
            break
    end_date = (cut - pd.Timedelta(days=1)) if cut is not None else win_end.end_time.normalize()
    start_date = win_start.start_time.normalize()
    in_months = ~outside_m
    trunc = in_months & (day > end_date)
    rule("DQ-13", "orders", f"Veri çekim kesintisi: günlük hacim önceki 28 gün medyanının %60'ı altına düşüp "
         f"toparlanmıyorsa kesik kabul edilir (son tam gün: {end_date:%Y-%m-%d})", "Kapsam",
         in_months.sum(), trunc.sum(), "Kesik günlerdeki siparişler in_window=0 ile işaretlenir")

    vol = monthly.rename("orders").to_frame()
    vol["month"] = vol.index.astype(str)
    vol["in_window"] = [(win_start <= p <= win_end) for p in vol.index]
    vol["below_threshold"] = ~good.values
    save(vol[["month", "orders", "in_window", "below_threshold"]].reset_index(drop=True), "monthly_order_volume")
    tail = daily.loc[end_date - pd.Timedelta(days=20):].rename("orders").to_frame()
    tail["ratio_to_28d_median"] = ratio.round(3)
    tail["in_window"] = tail.index <= end_date
    save(tail.reset_index(names="day").assign(day=lambda x: x.day.dt.strftime("%Y-%m-%d")), "daily_tail_cutoff")

    flags = dict(seq_issue=seq_bad, window=(f"{start_date:%Y-%m-%d}", f"{end_date:%Y-%m-%d}"))
    return pd.DataFrame(rules), flags


def clean(t: dict[str, pd.DataFrame], flags: dict) -> dict[str, pd.DataFrame]:
    tr = t["category_translation"].set_index("product_category_name").product_category_name_english
    prod = t["products"].rename(columns={"product_name_lenght": "product_name_length",
                                         "product_description_lenght": "product_description_length"})
    prod["category"] = prod.product_category_name.map(tr).fillna(prod.product_category_name).fillna("unknown")

    rev = (t["reviews"].sort_values(["order_id", "review_answer_timestamp"])
           .drop_duplicates("order_id", keep="last"))

    orders = t["orders"].copy()
    orders["seq_issue"] = flags["seq_issue"].astype(int)
    # Tahmini teslim tarihi gün bazında tutulur (saat bilgisi her zaman 00:00)
    orders["order_estimated_delivery_date"] = orders.order_estimated_delivery_date.dt.strftime("%Y-%m-%d")

    return {
        "orders": orders,
        "order_items": t["order_items"],
        "payments": t["payments"],
        "reviews": rev,
        "customers": t["customers"],
        "sellers": t["sellers"],
        "products": prod,
    }


def to_sqlite(tables: dict[str, pd.DataFrame], window: tuple[str, str]) -> None:
    DB_PATH.parent.mkdir(exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    with sqlite3.connect(DB_PATH) as conn:
        for name, df in tables.items():
            df = df.copy()
            for c in df.select_dtypes(include="datetime").columns:
                df[c] = df[c].dt.strftime("%Y-%m-%d %H:%M:%S")
            df.to_sql(name, conn, index=False)
            print(f"  {name:<12} {len(df):>8,} satır")
        conn.execute("CREATE TABLE analysis_window (window_start TEXT, window_end TEXT)")
        conn.execute("INSERT INTO analysis_window VALUES (?, ?)", window)
        for stmt in ["CREATE INDEX ix_items_order ON order_items(order_id)",
                     "CREATE INDEX ix_pay_order ON payments(order_id)",
                     "CREATE INDEX ix_rev_order ON reviews(order_id)",
                     "CREATE INDEX ix_prod ON products(product_id)",
                     "CREATE INDEX ix_cust ON customers(customer_id)"]:
            conn.execute(stmt)
        conn.executescript((SQL_DIR / "build" / "order_fact.sql").read_text(encoding="utf-8"))
        n = conn.execute("SELECT COUNT(*), SUM(in_window) FROM order_fact").fetchone()
        print(f"  order_fact   {n[0]:>8,} satır (analiz penceresinde: {n[1]:,})")


def main() -> None:
    print("Ham veri okunuyor ...")
    raw = read_raw()
    print("Veri kalitesi kuralları çalışıyor ...")
    dq, flags = run_dq(raw)
    save(dq, "dq_scorecard")
    print(dq[["dq_rule_id", "rule", "issues", "issue_rate"]].to_string(index=False))
    print(f"\nAnaliz penceresi: {flags['window'][0]} – {flags['window'][1]}")
    print("SQLite'a yükleniyor ...")
    to_sqlite(clean(raw, flags), flags["window"])
    print("Tamam:", DB_PATH)


if __name__ == "__main__":
    main()
