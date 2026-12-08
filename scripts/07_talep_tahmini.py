"""
Adım 7: Haftalık sipariş tahmini ve kargo kapasite planı (Black Friday 2018 hazırlığı).

Neden? Kasım 2017'de (Black Friday) haftalık sipariş normalin ~2 katına çıktı ve geç teslimat %4'ten %12'ye
fırladı. Kargo kapasitesi önceden ayarlanırsa bu tekrar etmez. Bunun için "Kasım 2018'de haftada kaç sipariş?"
sorusuna savunulabilir bir cevap gerekir.

Yöntem
  1. Haftalık sipariş serisi (2017-01 – 2018-08, eksik ilk/son haftalar hariç).
  2. Geriye dönük test (backtest): son 16 hafta, her hafta yalnızca geçmiş verilerle 1-4 hafta ilerisi tahmin edilir.
     Modeller: Naif (geçen hafta), 4 haftalık hareketli ortalama, doğrusal trend, Holt (trendli üstel düzleştirme).
     Ölçüt: MAPE (ortalama mutlak yüzde hata).
  3. En iyi model ile 2018-09 – 2018-12 tahmini; Black Friday haftası için 2017'de gözlenen artış katsayısı uygulanır.
  4. Hacim ↔ gecikme ilişkisi: haftalık hacim normalin üstüne çıktıkça geç teslimat oranı nasıl değişiyor?

Kısıt: Seride yalnızca bir Black Friday var; mevsimsellik tek gözlemle tahmin edilir, belirsizlik yüksektir.
Bu yüzden tahmin bir aralık (iyimser/kötümser) olarak verilir.

Çıktılar
  outputs/talep_haftalik.csv         haftalık sipariş, geç oranı
  outputs/talep_backtest.csv         model × ufuk MAPE
  outputs/talep_tahmin.csv           2018-09 – 2018-12 haftalık tahmin (alt/orta/üst)
  outputs/talep_hacim_gecikme.csv    hacim bandı × geç teslimat oranı

Çalıştırma:  python scripts/07_talep_tahmini.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import connect, save  # noqa: E402

BF_2017 = pd.Timestamp("2017-11-20")   # Black Friday 2017 (24.11) haftasının pazartesisi
BF_2018 = pd.Timestamp("2018-11-19")   # Black Friday 2018 (23.11) haftasının pazartesisi
BACKTEST_WEEKS = 16
HORIZONS = [1, 2, 3, 4]


def weekly() -> pd.DataFrame:
    with connect() as conn:
        d = pd.read_sql_query(
            """SELECT purchase_ts, is_late, is_valid_delivery FROM order_fact WHERE in_window = 1""",
            conn, parse_dates=["purchase_ts"])
    d["week"] = d.purchase_ts.dt.to_period("W-SUN").dt.start_time
    w = d.groupby("week").agg(orders=("purchase_ts", "count"),
                              late_rate=("is_late", lambda s: s[d.loc[s.index, "is_valid_delivery"] == 1].mean()))
    return w.iloc[1:-1]  # ilk ve son hafta eksik (pencere ay başı/sonu ile kesiliyor)


def holt(y: np.ndarray, h: int, alpha=0.5, beta=0.1) -> float:
    level, trend = y[0], y[1] - y[0]
    for v in y[1:]:
        prev = level
        level = alpha * v + (1 - alpha) * (level + trend)
        trend = beta * (level - prev) + (1 - beta) * trend
    return level + h * trend


def forecast(model: str, y: np.ndarray, h: int) -> float:
    if model == "Naif (geçen hafta)":
        return y[-1]
    if model == "4 haftalık ortalama":
        return y[-4:].mean()
    if model == "Doğrusal trend (son 26 hafta)":
        yy = y[-26:]
        b, a = np.polyfit(np.arange(len(yy)), yy, 1)
        return a + b * (len(yy) - 1 + h)
    if model == "Holt (üstel düzleştirme)":
        return holt(y[-52:], h)
    raise ValueError(model)


MODELS = ["Naif (geçen hafta)", "4 haftalık ortalama", "Doğrusal trend (son 26 hafta)", "Holt (üstel düzleştirme)"]


def main() -> None:
    w = weekly()
    save(w.reset_index().assign(week=lambda x: x.week.dt.strftime("%Y-%m-%d")).round(4), "talep_haftalik")
    y = w.orders.values.astype(float)
    # Black Friday haftasını içeren tahminler istisnai olduğu için backtest son 16 haftada (BF yok) yapılır.
    rows = []
    for model in MODELS:
        for h in HORIZONS:
            errs = []
            for t in range(len(y) - BACKTEST_WEEKS, len(y)):
                origin = t - h + 1
                if origin < 30:
                    continue
                pred = forecast(model, y[:origin], h)
                errs.append(abs(pred - y[t]) / y[t])
            rows.append(dict(model=model, horizon_weeks=h, mape=round(np.mean(errs), 4), n=len(errs)))
    bt = pd.DataFrame(rows)
    save(bt, "talep_backtest")
    piv = bt.pivot(index="model", columns="horizon_weeks", values="mape")
    print((piv * 100).round(1).to_string())
    best = piv.mean(axis=1).idxmin()
    print("En iyi model:", best)

    # Black Friday artış katsayısı: BF haftası / önceki 8 haftanın ortalaması
    base = w.loc[BF_2017 - pd.Timedelta(weeks=8): BF_2017 - pd.Timedelta(weeks=1), "orders"].mean()
    bf = w.loc[BF_2017, "orders"]
    post = w.loc[BF_2017 + pd.Timedelta(weeks=1), "orders"]
    uplift, uplift_post = bf / base, post / base
    print(f"BF 2017: {bf:.0f} sipariş, önceki 8 hafta ort. {base:.0f} → katsayı {uplift:.2f} (ertesi hafta {uplift_post:.2f})")

    # Tahmin: taban seviye = en iyi model; BF haftasında katsayı uygulanır. Aralık: backtest MAPE (4 hafta) ±
    last = w.index[-1]
    future = pd.date_range(last + pd.Timedelta(weeks=1), "2018-12-31", freq="W-MON")
    mape4 = piv.loc[best, 4]
    fc = []
    for i, wk in enumerate(future, start=1):
        level = forecast(best, y, min(i, 4)) if best != "Doğrusal trend (son 26 hafta)" else forecast(best, y, i)
        factor = uplift if wk == BF_2018 else (uplift_post if wk == BF_2018 + pd.Timedelta(weeks=1) else 1.0)
        mid = level * factor
        # Belirsizlik ufukla büyür; BF haftasında katsayı tek gözlemden geldiği için ek ±%25
        spread = mape4 * np.sqrt(i / 4) + (0.25 if factor != 1.0 else 0)
        fc.append(dict(week=wk.strftime("%Y-%m-%d"), orders_mid=round(mid), orders_low=round(mid * (1 - spread)),
                       orders_high=round(mid * (1 + spread)), is_black_friday_week=wk == BF_2018,
                       factor=round(factor, 3)))
    fc = pd.DataFrame(fc)
    fc["model"] = best
    fc["bf_2017_uplift"] = round(uplift, 3)
    save(fc, "talep_tahmin")
    print(fc.to_string(index=False))

    # Hacim ↔ gecikme: hafta hacmi / önceki 8 haftanın ortalaması
    ww = w.copy()
    ww["rel_volume"] = ww.orders / ww.orders.shift(1).rolling(8).mean()
    ww = ww.dropna()
    ww["band"] = pd.cut(ww.rel_volume, [0, 0.9, 1.1, 1.3, 10],
                        labels=["Normalin altı (<0,9×)", "Normal (0,9–1,1×)", "Yüksek (1,1–1,3×)", "Zirve (>1,3×)"])
    hv = ww.groupby("band", observed=True).agg(weeks=("orders", "count"), avg_orders=("orders", "mean"),
                                               avg_late_rate=("late_rate", "mean")).round(4).reset_index()
    save(hv, "talep_hacim_gecikme")
    print(hv.to_string(index=False))


if __name__ == "__main__":
    main()
