"""
Adım 8: A/B test tasarımı: örneklem büyüklüğü ve süre (veriden türetilmiş taban oranlarla).

Neden? Önerilerin bir kısmı (proaktif gecikme bildirimi, parçalı gönderim bilgilendirmesi) davranış varsayımına
dayanıyor. Bu varsayımlar tüm platformda uygulanmadan önce kontrollü bir deneyle ölçülmeli. Bir deneyin
"yapılabilir" olup olmadığı, taban oran, saptanmak istenen en küçük etki (MDE) ve haftalık uygun sipariş sayısına bağlıdır.

Deneyler
  E1  Proaktif gecikme bildirimi: gecikme riski olan siparişte müşteriye yeni tarih + özür mesajı.
      Birincil metrik: kötü yorum oranı (1-2 yıldız). Uygun kitle: geç kalan siparişler.
  E2  Parçalı gönderim bilgilendirmesi: çok kalemli siparişlerde "ürünleriniz ayrı paketlerde gelecek" bildirimi
      ve her paket için ayrı takip. Birincil metrik: kötü yorum oranı. Uygun kitle: çok kalemli siparişler.
  E3  (Neden birincil metrik değil?) 90 günlük tekrar alım: taban oran çok düşük olduğu için gereken örneklem dev.

Yöntem: İki oranlı z-testi, çift yönlü α = 0,05, güç = %80, 1:1 bölme, sipariş düzeyinde rastgele atama
(aynı müşteri iki kolu birden görmesin diye müşteri kimliğinin karmasıyla atanır).

Çıktılar
  outputs/ab_test_tabanlar.csv    taban oranlar ve haftalık uygun hacim (veriden)
  outputs/ab_test_orneklem.csv    deney × MDE → kol başına n, toplam n, süre (hafta)

Çalıştırma:  python scripts/08_ab_test_tasarimi.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import connect, expected_bad_after_survey_fix, load, post_survey_fix_late_bad_rate, save  # noqa: E402

ALPHA, POWER = 0.05, 0.80


def n_per_arm(p1: float, p2: float, alpha=ALPHA, power=POWER) -> int:
    za, zb = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
    pbar = (p1 + p2) / 2
    num = (za * np.sqrt(2 * pbar * (1 - pbar)) + zb * np.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return int(np.ceil(num / (p1 - p2) ** 2))


def main() -> None:
    with connect() as conn:
        d = pd.read_sql_query(
            """SELECT purchase_ts, is_late, delay_days, n_items, review_score, review_before_delivery, purchase_month
               FROM order_fact WHERE in_window = 1 AND is_valid_delivery = 1""", conn, parse_dates=["purchase_ts"])
    weeks = (d.purchase_ts.max() - d.purchase_ts.min()).days / 7
    last12 = d[d.purchase_ts >= d.purchase_ts.max() - pd.Timedelta(days=364)]
    rv = d[d.review_score.notna()]

    late = rv[rv.is_late == 1]
    # E1, docs/07 kural 5 gereği anket düzeltmesinden (BR-04) SONRA yürütülür. Bu yüzden taban oran bugünkü %62
    # değil, geç siparişlerin ürün geldikten sonra alacağı kötü yorum oranıdır (gecikme bandına göre standart; orta değer).
    fix = post_survey_fix_late_bad_rate(rv)
    multi = rv[rv.n_items > 1]
    rep = load("14_ilk_deneyim_tekrar_alim").set_index("first_experience")
    bases = pd.DataFrame([
        dict(experiment="E1 Proaktif gecikme bildirimi", population="Geç kalan siparişler (yorumlu)",
             metric="Kötü yorum oranı (1-2 yıldız), anket düzeltmesi sonrası", baseline=round(fix["mid"], 4),
             baseline_low=round(fix["low"], 4), baseline_high=round(fix["high"], 4),
             baseline_current_survey=round((late.review_score <= 2).mean(), 4),
             weekly_eligible_avg=round(len(late) / weeks, 1),
             weekly_eligible_last12m=round((last12.is_late == 1).sum() / 52, 1)),
        dict(experiment="E2 Parçalı gönderim bilgilendirmesi", population="Çok kalemli siparişler (yorumlu)",
             metric="Kötü yorum oranı (1-2 yıldız), anket düzeltmesi sonrası",
             baseline=round(expected_bad_after_survey_fix(multi, fix).mean(), 4),
             baseline_current_survey=round((multi.review_score <= 2).mean(), 4),
             weekly_eligible_avg=round(len(multi) / weeks, 1),
             weekly_eligible_last12m=round((last12.n_items > 1).sum() / 52, 1)),
        dict(experiment="E3 Tekrar alım (birincil metrik adayı)", population="İlk kez alışveriş yapan müşteriler",
             metric="90 günde tekrar alım oranı", baseline=round(rep.loc["Tüm müşteriler", "repeat_rate_90d"], 5),
             weekly_eligible_avg=round(rep.loc["Tüm müşteriler", "customers"] / weeks, 1),
             weekly_eligible_last12m=np.nan),
    ])
    save(bases, "ab_test_tabanlar")

    rows = []
    plans = {
        "E1 Proaktif gecikme bildirimi": [0.03, 0.05, 0.06, 0.08, 0.10],   # mutlak puan düşüş (0,06 = business case L5 Baz)
        "E2 Parçalı gönderim bilgilendirmesi": [0.02, 0.03, 0.05, 0.08],
        "E3 Tekrar alım (birincil metrik adayı)": [0.001, 0.002, 0.003, 0.005],  # mutlak puan artış
    }
    for _, b in bases.iterrows():
        weekly = b.weekly_eligible_last12m if not np.isnan(b.weekly_eligible_last12m) else b.weekly_eligible_avg
        for mde in plans[b.experiment]:
            p2 = b.baseline - mde if b.experiment.startswith(("E1", "E2")) else b.baseline + mde
            n = n_per_arm(b.baseline, p2)
            rows.append(dict(experiment=b.experiment, baseline=b.baseline, mde_abs=mde,
                             mde_rel=round(mde / b.baseline, 3), target=round(p2, 5), n_per_arm=n, n_total=2 * n,
                             weekly_eligible=weekly, weeks_needed=round(2 * n / weekly, 1)))
    res = pd.DataFrame(rows)
    # E1 taban oranı belirsiz (%27–%50): aynı MDE için en kötü durumda (taban %50'ye yakın) gereken örneklem
    e1 = bases.iloc[0]
    worst = max(e1.baseline_low, e1.baseline_high, key=lambda p: p * (1 - p))
    res["n_per_arm_worst_baseline"] = [
        n_per_arm(worst, worst - r.mde_abs) if r.experiment.startswith("E1") else np.nan for r in res.itertuples()]
    res["weeks_needed_worst_baseline"] = (2 * res.n_per_arm_worst_baseline / res.weekly_eligible).round(1)
    save(res, "ab_test_orneklem")
    print(bases.to_string(index=False))
    print(res.to_string(index=False))


if __name__ == "__main__":
    main()
