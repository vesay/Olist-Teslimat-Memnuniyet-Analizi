"""
Adım 6: Teslim tarihi vaadi (ETA) simülasyonu: "Daha kısa ve daha güvenilir bir vaat mümkün mü?"

Mevcut durum: Olist müşteriye ortalama ~24 gün söz veriyor, sipariş ortalama ~12,5 günde geliyor; buna rağmen
siparişlerin %6,8'i geç kalıyor. Vaat koşullara (kargo krizi, Black Friday) uyum sağlamıyor.

Karşılaştırılan politikalar
  1. Mevcut Olist vaadi
  2. Basit kural: rota (satıcı eyaleti → müşteri eyaleti) bazında son 7 haftanın P90 / P95 teslim süresi
  3. ETA modeli: Quantile gradient boosting (HistGradientBoostingRegressor, loss="quantile").
     Özellikler: rota, aynı eyalet mi, kargo ücreti (mesafe/hacim göstergesi), ürün tutarı, toplam ağırlık,
     kalem sayısı, satıcının geçmiş hazırlama süresi ve kargoya geç veriş oranı, haftanın günü, ay,
     son 14 günde o eyalete teslim edilen siparişlerin ortalama süresi (anlık kriz sinyali).

Veri sızıntısı yok: M ayının siparişleri için model, yalnızca M'den önce TESLİM EDİLMİŞ ve [M-180 gün, M-30 gün)
arasında verilmiş siparişlerle eğitilir (30 gün tamponu, henüz teslim edilmemiş yavaş siparişlerin dışarıda
kalmasından doğan iyimserlik yanlılığını azaltır). Satıcı geçmişi ve kriz sinyali de yalnızca o güne kadar
bilinen teslimatlardan hesaplanır. Model her ay yeniden eğitilir.

Değerlendirme: 2017-07 – 2018-08. Gerçek teslim tarihleri aynen kalır; yalnızca vaat değişir.
Memnuniyet etkisi: "aynı teslim süresinde vaadi aşan sipariş çok daha kötü puan alıyor" bulgusuna
(outputs/beklenti_etkisi.csv) dayanarak, (teslim süresi bandı × geç mi) kötü yorum oranları uygulanır.
Bu bir tahmindir; doğrulaması A/B testi ile yapılır (docs/07_ab_test_plani.md).

Çıktılar
  outputs/beklenti_etkisi.csv     teslim süresi bandı × geç/zamanında kötü yorum oranı
  outputs/eta_simulasyonu.csv     politika × (ortalama vaat, geç oranı, kriz dönemi geç oranı, tahmini kötü yorum)
  outputs/eta_haftalik.csv        mevcut vs önerilen politika, haftalık
  outputs/eta_rota_ornekleri.csv  önerilen politikada rota bazında vaat değişimi

Çalıştırma:  python scripts/06_teslim_tarihi_simulasyonu.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import connect, save  # noqa: E402

EVAL_START = pd.Timestamp("2017-07-01")
EVAL_END = pd.Timestamp("2018-09-01")
CRISIS = ("2018-02", "2018-03")
MIN_OBS = 30
SEED = 42
FEATURES = ["route_code", "seller_state_code", "customer_state_code", "same_state", "freight_value",
            "items_value", "weight_kg", "n_items", "seller_hist_handling", "seller_hist_late_handoff",
            "weekday", "month", "recent_state_days", "recent_platform_days"]
CATEGORICAL = ["route_code", "seller_state_code", "customer_state_code", "weekday", "month"]


# ----------------------------------------------------------------------------- veri
def load_orders() -> pd.DataFrame:
    with connect() as conn:
        d = pd.read_sql_query(
            """SELECT f.order_id, f.purchase_ts, f.carrier_ts, f.delivered_ts, f.estimated_date, f.delivery_days,
                      f.is_late, f.seller_state, f.customer_state, f.purchase_month, f.review_score,
                      f.review_before_delivery,
                      f.main_seller_id, f.freight_value, f.items_value, f.n_items, f.seller_handling_days,
                      f.seller_late_handoff, w.weight_g
               FROM order_fact f
               LEFT JOIN (SELECT oi.order_id, SUM(p.product_weight_g) AS weight_g
                          FROM order_items oi JOIN products p ON p.product_id = oi.product_id
                          GROUP BY oi.order_id) w ON w.order_id = f.order_id
               WHERE f.in_window = 1 AND f.is_valid_delivery = 1 AND f.seller_state IS NOT NULL""",
            conn, parse_dates=["purchase_ts", "carrier_ts", "delivered_ts", "estimated_date"])
    d["route"] = d.seller_state + "→" + d.customer_state
    d["purchase_day"] = d.purchase_ts.dt.normalize()
    d["delivered_day"] = d.delivered_ts.dt.normalize()
    d["days"] = (d.delivered_day - d.purchase_day).dt.days          # gün bazında gerçekleşen süre
    d["current_promise"] = (d.estimated_date - d.purchase_day).dt.days
    d["same_state"] = (d.seller_state == d.customer_state).astype(int)
    d["weight_kg"] = d.weight_g / 1000
    d["weekday"] = d.purchase_ts.dt.day_of_week
    d["month"] = d.purchase_ts.dt.month
    d["week"] = d.purchase_day.dt.to_period("W-SUN").dt.start_time
    # Model kategorik değişken başına en fazla 255 değer kabul eder: en sık 250 rota ayrı, kalanı "diğer"
    top_routes = d.route.value_counts().index[:250]
    d["route_code"] = d.route.where(d.route.isin(top_routes), "DİĞER").astype("category").cat.codes
    for col, src in [("seller_state_code", "seller_state"), ("customer_state_code", "customer_state")]:
        d[col] = d[src].astype("category").cat.codes
    d["recent_state_days"] = recent_signal(d, by="customer_state", window=14)
    d["recent_platform_days"] = recent_signal(d, by=None, window=7)
    return d.sort_values("purchase_ts").reset_index(drop=True)


def recent_signal(d: pd.DataFrame, by: str | None, window: int) -> pd.Series:
    """Satın alma gününden önceki `window` günde TESLİM EDİLMİŞ siparişlerin ortalama süresi (sızıntısız)."""
    keys = [by] if by else []
    daily = d.groupby(keys + ["delivered_day"]).days.agg(["sum", "count"]).reset_index()
    out = pd.Series(np.nan, index=d.index)
    groups = daily.groupby(by) if by else [(None, daily)]
    for key, g in groups:
        g = g.set_index("delivered_day").asfreq("D", fill_value=0) if not by else \
            g.drop(columns=by).set_index("delivered_day").asfreq("D", fill_value=0)
        roll = g[["sum", "count"]].rolling(window, min_periods=1).sum().shift(1)  # o gün hariç, öncesi
        mean = (roll["sum"] / roll["count"].replace(0, np.nan))
        mask = (d[by] == key) if by else pd.Series(True, index=d.index)
        out[mask] = d.loc[mask, "purchase_day"].map(mean).values
    return out


def seller_history(train: pd.DataFrame) -> pd.DataFrame:
    s = train.groupby("main_seller_id").agg(n=("order_id", "count"), h=("seller_handling_days", "mean"),
                                            l=("seller_late_handoff", "mean"))
    prior_h, prior_l, k = train.seller_handling_days.mean(), train.seller_late_handoff.mean(), 20
    # Az siparişli satıcı için platform ortalamasına doğru küçültme (empirical Bayes)
    s["seller_hist_handling"] = (s.h * s.n + prior_h * k) / (s.n + k)
    s["seller_hist_late_handoff"] = (s.l * s.n + prior_l * k) / (s.n + k)
    return s[["seller_hist_handling", "seller_hist_late_handoff"]], prior_h, prior_l


# ----------------------------------------------------------------------------- politikalar
def model_promises(d: pd.DataFrame, quantiles: list[float]) -> dict[float, pd.Series]:
    out = {q: pd.Series(np.nan, index=d.index) for q in quantiles}
    for m in pd.period_range(EVAL_START, EVAL_END - pd.Timedelta(days=1), freq="M"):
        m0 = m.start_time
        train = d[(d.purchase_day >= m0 - pd.Timedelta(days=180)) & (d.purchase_day < m0 - pd.Timedelta(days=30))
                  & (d.delivered_day < m0)].copy()
        target = d.purchase_day.dt.to_period("M") == m
        hist, ph, pl = seller_history(train)
        test = d.loc[target].copy()
        for frame in (train, test):
            frame["seller_hist_handling"] = frame.main_seller_id.map(hist.seller_hist_handling).fillna(ph)
            frame["seller_hist_late_handoff"] = frame.main_seller_id.map(hist.seller_hist_late_handoff).fillna(pl)
        for q in quantiles:
            model = HistGradientBoostingRegressor(loss="quantile", quantile=q, max_iter=300, learning_rate=0.06,
                                                  max_leaf_nodes=31, min_samples_leaf=40, random_state=SEED,
                                                  categorical_features=[FEATURES.index(c) for c in CATEGORICAL])
            model.fit(train[FEATURES], train.days)
            out[q][target] = np.ceil(np.clip(model.predict(test[FEATURES]), 1, None))
        print(f"  {m}: eğitim {len(train):,} / tahmin {target.sum():,}")
    return out


def rule_promises(d: pd.DataFrame, q: float) -> pd.Series:
    promise = pd.Series(np.nan, index=d.index)
    for w in sorted(d.loc[(d.purchase_day >= EVAL_START), "week"].unique()):
        ref = d[(d.purchase_day >= w - pd.Timedelta(days=63)) & (d.purchase_day < w - pd.Timedelta(days=14))
                & (d.delivered_day < w)]
        r = ref.groupby("route").days.agg(n="count", v=lambda s: s.quantile(q))
        st = ref.groupby("customer_state").days.agg(n="count", v=lambda s: s.quantile(q))
        t = d.week == w
        v = d.loc[t, "route"].map(r.v.where(r.n >= MIN_OBS)).fillna(
            d.loc[t, "customer_state"].map(st.v.where(st.n >= MIN_OBS))).fillna(ref.days.quantile(q))
        promise[t] = np.ceil(v)
    return promise


# ----------------------------------------------------------------------------- değerlendirme
def expectation_effect(d: pd.DataFrame) -> pd.DataFrame:
    r = d[d.review_score.notna()].copy()
    r["bad"] = (r.review_score <= 2).astype(int)
    r["band"] = pd.cut(r.delivery_days, [0, 5, 10, 15, 20, 25, 30, 40, 200],
                       labels=["0-5", "6-10", "11-15", "16-20", "21-25", "26-30", "31-40", "40+"])
    t = r.groupby(["band", "is_late"], observed=True).bad.agg(["mean", "count"]).unstack("is_late")
    t.columns = ["bad_on_time", "bad_late", "n_on_time", "n_late"]
    # Sağlamlık: geç siparişlerde yalnızca ürün GELDİKTEN SONRA yazılan yorumlar (anket zamanlaması etkisi ayıklanmış)
    la = r[(r.is_late == 1) & (r.review_before_delivery == 0)].groupby("band", observed=True).bad.agg(["mean", "count"])
    la.columns = ["bad_late_after_delivery", "n_late_after_delivery"]
    return t.join(la).reset_index().round(4)


def bad_rate_fn(d: pd.DataFrame):
    r = d[d.review_score.notna()].assign(bad=lambda x: (x.review_score <= 2).astype(int),
                                         band=lambda x: np.minimum(x.days // 5, 9))
    tab = r.groupby(["band", "is_late"]).bad.mean()
    overall = r.groupby("is_late").bad.mean()

    def f(days: pd.Series, late: pd.Series) -> np.ndarray:
        idx = pd.MultiIndex.from_arrays([np.minimum(days // 5, 9).values, late.values])
        v = tab.reindex(idx).values
        return np.where(np.isnan(v), overall.reindex(late.values).values, v)
    return f


def evaluate(d: pd.DataFrame, promise: pd.Series, name: str, bad_fn) -> dict:
    e = d.loc[promise.notna()].assign(promise=promise.dropna())
    e["late_new"] = (e.days > e.promise).astype(int)
    crisis = e.purchase_month.isin(CRISIS)
    rv = e.review_score.notna()
    return dict(policy=name, orders=len(e),
                avg_promised_days=round(e.promise.mean(), 2), median_promised_days=float(e.promise.median()),
                late_rate=round(e.late_new.mean(), 4), late_orders=int(e.late_new.sum()),
                late_rate_normal=round(e.loc[~crisis, "late_new"].mean(), 4),
                late_rate_crisis=round(e.loc[crisis, "late_new"].mean(), 4),
                share_7plus_days_early=round((e.promise - e.days >= 7).mean(), 4),
                expected_bad_reviews=int(round(bad_fn(e.loc[rv, "days"], e.loc[rv, "late_new"]).sum())),
                reviews=int(rv.sum()))


def main() -> None:
    print("Veri ve özellikler hazırlanıyor ...")
    d = load_orders()
    save(expectation_effect(d), "beklenti_etkisi")
    bad_fn = bad_rate_fn(d)
    in_eval = (d.purchase_day >= EVAL_START)

    policies = {"Mevcut (Olist vaadi)": d.current_promise.where(in_eval)}
    print("Basit kural (rota yüzdeliği) ...")
    for q in (0.90, 0.95):
        policies[f"Kural: rota P{int(q * 100)}"] = rule_promises(d, q)
    print("ETA modeli (aylık yeniden eğitim) ...")
    qs = [0.80, 0.85, 0.90, 0.95]
    for q, s in model_promises(d, qs).items():
        policies[f"Model: P{int(q * 100)}"] = s
    # Hibrit: mevcut vaadi koru, model daha uzun süre öngörüyorsa (risk sinyali) vaadi uzat
    for q in (0.85, 0.90):
        policies[f"Hibrit: max(mevcut, model P{int(q * 100)})"] = np.maximum(
            policies["Mevcut (Olist vaadi)"], policies[f"Model: P{int(q * 100)}"])

    # Ortak sipariş kümesi: tüm politikaların vaat üretebildiği siparişler (adil karşılaştırma)
    common = pd.concat(policies.values(), axis=1).notna().all(axis=1)
    rows = [evaluate(d, s.where(common), n, bad_fn) for n, s in policies.items()]
    res = pd.DataFrame(rows)
    base = res.iloc[0]
    res["promised_days_change"] = (res.avg_promised_days - base.avg_promised_days).round(2)
    res["late_orders_change"] = res.late_orders - base.late_orders
    res["bad_reviews_change"] = res.expected_bad_reviews - base.expected_bad_reviews
    save(res, "eta_simulasyonu")
    print(res[["policy", "orders", "avg_promised_days", "late_rate", "late_rate_normal", "late_rate_crisis",
               "share_7plus_days_early", "expected_bad_reviews", "bad_reviews_change"]].to_string(index=False))

    # Önerilen politika: ortalama vaadi en fazla 1 gün uzatıp tahmini kötü yorumu en çok azaltan politika.
    # (Hiçbir politika vaadi kısaltıp geç oranını koruyamadı → "vaadi kısalt" hipotezi reddedildi.)
    shorter_ok = res[(res.index > 0) & (res.late_rate <= base.late_rate) & (res.avg_promised_days < base.avg_promised_days)]
    res["shorter_and_not_later"] = res.index.isin(shorter_ok.index)
    save(res, "eta_simulasyonu")
    cand = res[(res.index > 0) & (res.promised_days_change <= 1.0)]
    best = cand.sort_values("expected_bad_reviews").iloc[0].policy
    print(f"\nÖnerilen politika: {best}")
    pd.DataFrame([{"recommended_policy": best}]).pipe(save, "eta_onerilen")

    e = d[common].copy()
    e["promise_new"] = policies[best][common]
    e["late_current"] = (e.days > e.current_promise).astype(int)
    e["late_new"] = (e.days > e.promise_new).astype(int)
    wk = e.groupby("week").agg(orders=("order_id", "count"), late_rate_current=("late_current", "mean"),
                               late_rate_new=("late_new", "mean"), promise_current=("current_promise", "mean"),
                               promise_new=("promise_new", "mean"), actual_days=("days", "mean"))
    wk = wk[wk.orders >= 100].round(4).reset_index()
    wk["week"] = wk.week.dt.strftime("%Y-%m-%d")
    save(wk, "eta_haftalik")

    routes = (e.groupby("route").agg(orders=("order_id", "count"), promise_current=("current_promise", "mean"),
                                     promise_new=("promise_new", "mean"), actual_days=("days", "mean"),
                                     late_current=("late_current", "mean"), late_new=("late_new", "mean"))
              .query("orders >= 500").sort_values("orders", ascending=False).round(3).reset_index())
    save(routes, "eta_rota_ornekleri")
    print(routes.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
