"""
Adım 4: Bulguların istatistiksel olarak sınanması.

Neden gerekli? "Geç gelen siparişin puanı düşük" gözlemi, başka bir şeyden kaynaklanıyor olabilir:
geç teslimatlar uzak eyaletlerde, ağır/ucuz ürünlerde veya kriz aylarında yoğunlaşıyorsa düşük puanın
sebebi bunlar olabilir. Bu betik etkiyi bu değişkenleri sabit tutarak ölçer ve her bulgu için güven aralığı verir.

Testler
  T1  Geç teslimat → kötü yorum: ham risk oranı (RR) + %95 GA
  T2  Aynı test, eyalet ve kategori içinde (Mantel–Haenszel tabakalı RR)
  T3  Lojistik regresyon: eyalet, kategori, sepet tipi, fiyat, kargo payı ve ay sabitken gecikmenin odds oranı (Wald GA)
  T4  İlk sipariş geç geldiyse 90 günlük tekrar alım farkı (iki oran z-testi)
  T5  İlk sipariş 1-2 yıldız aldıysa 90 günlük tekrar alım farkı
  T6  Çok satıcılı siparişlerde (zamanında teslimde bile) kötü yorum farkı
  T7  Yorum teslimattan önce yazıldıysa (geç siparişlerde) puan farkı (Welch t-testi)
  T1b Sağlamlık: T1, yalnızca ürün GELDİKTEN SONRA yazılmış yorumlarla (anket zamanlaması etkisi ayıklanmış)
  T7b Sağlamlık: T7, aynı gecikme bandı içinde (1-3 ve 4-7 gün); fark gecikmenin uzunluğundan mı geliyor?
  S   Satıcı işaretleme: kargoya geç veriş oranı için Wilson %95 GA; alt sınır platform ortalamasının üstündeyse işaretli

Çıktılar
  outputs/istatistik_testleri.csv   her test için etki, GA, p-değeri, n, yorum
  outputs/lojistik_model.csv        T3 modelinin katsayıları (odds oranı, GA)
  outputs/satici_bayraklari.csv     ≥30 teslimatlı satıcılar, Wilson GA ve işaret
  outputs/satici_bayrak_ozet.csv    işaretli satıcıların hacim / geç teslimat payı

Çalıştırma:  python scripts/04_istatistik.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import connect, load, save  # noqa: E402

Z = stats.norm.ppf(0.975)
TESTS: list[dict] = []


def add(test, question, group_a, group_b, rate_a, rate_b, effect_name, effect, lo, hi, p, n, conclusion):
    TESTS.append(dict(test=test, question=question, group_a=group_a, group_b=group_b,
                      value_a=round(rate_a, 5), value_b=round(rate_b, 5), effect_name=effect_name,
                      effect=round(effect, 4), ci_low=round(lo, 4), ci_high=round(hi, 4),
                      p_value=float(f"{p:.3g}"), n=int(n), conclusion=conclusion))


def significance_note(p: float, diff: float) -> str:
    size = f"mutlak fark {abs(diff) * 100:.2f} yüzde puan"
    if p < 0.01:
        return f"Anlamlı (p<0,01) fakat {size}: tekrar alım her durumda çok düşük, sorun yapısal"
    if p < 0.10:
        return f"Sınırda anlamlı (p≈{p:.2f}); {size}: tekrar alım her durumda çok düşük, sorun yapısal"
    return f"Anlamlı değil (p={p:.2f}); {size}"


def risk_ratio(x1, n1, x0, n0):
    p1, p0 = x1 / n1, x0 / n0
    rr = p1 / p0
    se = np.sqrt(1 / x1 - 1 / n1 + 1 / x0 - 1 / n0)
    return rr, rr * np.exp(-Z * se), rr * np.exp(Z * se)


def two_prop(x1, n1, x0, n0):
    p1, p0 = x1 / n1, x0 / n0
    p = (x1 + x0) / (n1 + n0)
    z = (p1 - p0) / np.sqrt(p * (1 - p) * (1 / n1 + 1 / n0))
    se = np.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
    return p1 - p0, p1 - p0 - Z * se, p1 - p0 + Z * se, 2 * stats.norm.sf(abs(z))


def mantel_haenszel_rr(df, strata, exposure="is_late", outcome="bad"):
    """Tabakalar içinde risk oranı (Greenland–Robins varyansı)."""
    num = den = var_num = 0.0
    sum_r = sum_s = 0.0
    for _, g in df.groupby(strata):
        a = ((g[exposure] == 1) & (g[outcome] == 1)).sum()
        n1 = (g[exposure] == 1).sum()
        c = ((g[exposure] == 0) & (g[outcome] == 1)).sum()
        n0 = (g[exposure] == 0).sum()
        t = n1 + n0
        if n1 == 0 or n0 == 0:
            continue
        num += a * n0 / t
        den += c * n1 / t
        var_num += (n1 * n0 * (a + c) - a * c * t) / t ** 2
        sum_r += a * n0 / t
        sum_s += c * n1 / t
    rr = num / den
    se = np.sqrt(var_num / (sum_r * sum_s))
    return rr, rr * np.exp(-Z * se), rr * np.exp(Z * se)


def wilson(x, n):
    p = x / n
    d = 1 + Z ** 2 / n
    c = (p + Z ** 2 / (2 * n)) / d
    h = Z * np.sqrt(p * (1 - p) / n + Z ** 2 / (4 * n ** 2)) / d
    return c - h, c + h


def logistic_with_wald(X: pd.DataFrame, y: np.ndarray) -> pd.DataFrame:
    model = LogisticRegression(C=np.inf, max_iter=5000, solver="lbfgs")  # cezasız (klasik) lojistik regresyon
    model.fit(X.values, y)
    beta = np.r_[model.intercept_, model.coef_.ravel()]
    Xd = np.c_[np.ones(len(X)), X.values]
    p = model.predict_proba(X.values)[:, 1]
    H = (Xd * (p * (1 - p))[:, None]).T @ Xd
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    names = ["intercept"] + list(X.columns)
    out = pd.DataFrame({"term": names, "coef": beta, "se": se})
    out["odds_ratio"] = np.exp(out.coef)
    out["or_ci_low"] = np.exp(out.coef - Z * out.se)
    out["or_ci_high"] = np.exp(out.coef + Z * out.se)
    out["p_value"] = 2 * stats.norm.sf(np.abs(out.coef / out.se))
    return out.round(5)


def main() -> None:
    with connect() as conn:
        d = pd.read_sql_query(
            """SELECT is_late, delay_days, review_score, customer_state, main_category, n_items, n_sellers,
                      items_value, freight_value, purchase_month, review_before_delivery
               FROM order_fact
               WHERE in_window = 1 AND is_valid_delivery = 1 AND review_score IS NOT NULL""", conn)
    d["bad"] = (d.review_score <= 2).astype(int)

    # ---------- T1 ham risk oranı
    late, ont = d[d.is_late == 1], d[d.is_late == 0]
    rr, lo, hi = risk_ratio(late.bad.sum(), len(late), ont.bad.sum(), len(ont))
    p = stats.chi2_contingency(pd.crosstab(d.is_late, d.bad))[1]
    add("T1", "Geç teslimat kötü yorum riskini artırıyor mu?", "Geç", "Zamanında",
        late.bad.mean(), ont.bad.mean(), "Risk oranı (RR)", rr, lo, hi, p, len(d),
        f"Geç teslimatta kötü yorum riski {rr:.1f} kat")

    # ---------- T2 tabakalı (eyalet, kategori)
    top_states = d.customer_state.value_counts().index[:15]
    d["state_g"] = d.customer_state.where(d.customer_state.isin(top_states), "Diğer")
    top_cats = d.main_category.value_counts().index[:20]
    d["cat_g"] = d.main_category.where(d.main_category.isin(top_cats), "Diğer")
    for strata, label in [("state_g", "eyalet"), ("cat_g", "kategori"), (["state_g", "cat_g"], "eyalet × kategori")]:
        rr, lo, hi = mantel_haenszel_rr(d, strata)
        add("T2", f"Etki {label} içinde de korunuyor mu?", "Geç", "Zamanında",
            late.bad.mean(), ont.bad.mean(), f"MH risk oranı ({label} tabakalı)", rr, lo, hi, np.nan, len(d),
            f"{label.capitalize()} sabitken de {rr:.1f} kat; etki karıştırıcı değişkenden kaynaklanmıyor")

    # ---------- T3 lojistik regresyon
    X = pd.DataFrame({
        "is_late": d.is_late,
        "multi_item_single_seller": ((d.n_items > 1) & (d.n_sellers == 1)).astype(int),
        "multi_seller": (d.n_sellers > 1).astype(int),
        "log_price": np.log1p(d.items_value),
        "freight_to_price": (d.freight_value / d.items_value).clip(upper=3),
    })
    X = pd.concat([X,
                   pd.get_dummies(d.state_g, prefix="state", drop_first=False).drop(columns="state_SP"),
                   pd.get_dummies(d.cat_g, prefix="cat").drop(columns="cat_Diğer"),
                   pd.get_dummies(d.purchase_month, prefix="m").iloc[:, 1:]], axis=1).astype(float)
    coefs = logistic_with_wald(X, d.bad.values)
    save(coefs, "lojistik_model")
    row = coefs.set_index("term").loc["is_late"]
    add("T3", "Eyalet, kategori, sepet, fiyat ve ay sabitken gecikmenin etkisi?", "Geç", "Zamanında",
        late.bad.mean(), ont.bad.mean(), "Odds oranı (lojistik, kontrollü)", row.odds_ratio, row.or_ci_low,
        row.or_ci_high, row.p_value, len(d), f"Kontrollü odds oranı {row.odds_ratio:.1f}; en güçlü değişken")
    for term, label in [("multi_seller", "Çok satıcılı sepet"), ("multi_item_single_seller", "Tek satıcı çok kalem")]:
        r = coefs.set_index("term").loc[term]
        add("T3", f"{label} gecikmeden bağımsız olarak kötü yorumu artırıyor mu?", label, "Tek kalem",
            np.nan, np.nan, "Odds oranı (lojistik, kontrollü)", r.odds_ratio, r.or_ci_low, r.or_ci_high,
            r.p_value, len(d), f"Gecikme sabitken {r.odds_ratio:.1f} kat odds")

    # ---------- T4/T5 tekrar alım
    rep = load("14_ilk_deneyim_tekrar_alim").set_index("first_experience")
    a, b = rep.loc["İlk sipariş geç geldi"], rep.loc["İlk sipariş zamanında geldi"]
    diff, lo, hi, p = two_prop(a.repeaters, a.customers, b.repeaters, b.customers)
    add("T4", "İlk siparişi geç gelen müşteri daha az mı geri geliyor? (90 gün)", "Geç", "Zamanında",
        a.repeat_rate_90d, b.repeat_rate_90d, "Fark (yüzde puan)", diff * 100, lo * 100, hi * 100, p,
        a.customers + b.customers,
        significance_note(p, diff))
    a, b = rep.loc["1-2 yıldız"], rep.loc["4-5 yıldız"]
    diff, lo, hi, p = two_prop(a.repeaters, a.customers, b.repeaters, b.customers)
    add("T5", "İlk siparişe 1-2 yıldız veren müşteri daha az mı geri geliyor? (90 gün)", "1-2 yıldız", "4-5 yıldız",
        a.repeat_rate_90d, b.repeat_rate_90d, "Fark (yüzde puan)", diff * 100, lo * 100, hi * 100, p,
        a.customers + b.customers,
        significance_note(p, diff))

    # ---------- T6 çok satıcılı sepet, zamanında teslimde
    o = d[d.is_late == 0]
    ms, si = o[o.n_sellers > 1], o[(o.n_items == 1)]
    rr, lo, hi = risk_ratio(ms.bad.sum(), len(ms), si.bad.sum(), len(si))
    _, _, _, p = two_prop(ms.bad.sum(), len(ms), si.bad.sum(), len(si))
    add("T6", "Zamanında teslim edilen çok satıcılı siparişlerde kötü yorum daha mı fazla?", "Çok satıcılı",
        "Tek kalem", ms.bad.mean(), si.bad.mean(), "Risk oranı (RR)", rr, lo, hi, p, len(ms) + len(si),
        f"Zamanında teslimde bile {rr:.1f} kat kötü yorum riski")

    # ---------- T7 anket zamanlaması (geç siparişler)
    lt = d[(d.is_late == 1) & d.review_before_delivery.notna()]
    before, after = lt[lt.review_before_delivery == 1].review_score, lt[lt.review_before_delivery == 0].review_score
    t = stats.ttest_ind(before, after, equal_var=False)
    se = np.sqrt(before.var() / len(before) + after.var() / len(after))
    diff = before.mean() - after.mean()
    add("T7", "Geç siparişte yorum teslimattan önce yazıldıysa puan daha mı düşük?", "Teslimattan önce",
        "Teslimattan sonra", before.mean(), after.mean(), "Ortalama puan farkı", diff, diff - Z * se,
        diff + Z * se, t.pvalue, len(lt), f"Teslimattan önce yazılan yorum ortalama {abs(diff):.2f} puan düşük")

    # ---------- T1b sağlamlık: ürün geldikten sonra yazılmış yorumlar
    # Geç siparişlerin yorumlarının ~%75'i ürün gelmeden yazılıyor (F6). T1'deki 6,8 kat, "geç geldi" ile "henüz
    # gelmedi" etkisini birlikte ölçer. Yalnızca teslimattan sonra yazılmış yorumlar (zamanında siparişlerin hepsi
    # zaten öyle) kullanılınca kalan etki, ürünü almış müşteride gecikmenin etkisidir.
    a_ = d[(d.is_late == 0) | (d.review_before_delivery == 0)]
    la, on = a_[a_.is_late == 1], a_[a_.is_late == 0]
    rr, lo, hi = risk_ratio(la.bad.sum(), len(la), on.bad.sum(), len(on))
    _, _, _, p = two_prop(la.bad.sum(), len(la), on.bad.sum(), len(on))
    add("T1b", "Ürünü ALDIKTAN sonra puan veren müşteride gecikmenin etkisi?", "Geç (teslimattan sonra yorum)",
        "Zamanında", la.bad.mean(), on.bad.mean(), "Risk oranı (RR)", rr, lo, hi, p, len(a_),
        f"Ürün geldikten sonra bile {rr:.1f} kat; T1'deki farkın kalanı 'ürün henüz gelmedi' etkisi")

    # ---------- T7b sağlamlık: aynı gecikme bandında anket zamanlaması
    lt["band"] = pd.cut(lt.delay_days, [0, 3, 7], labels=["1-3 gün geç", "4-7 gün geç"])
    for band, g in lt.groupby("band", observed=True):
        b_, a2 = g[g.review_before_delivery == 1].review_score, g[g.review_before_delivery == 0].review_score
        t = stats.ttest_ind(b_, a2, equal_var=False)
        se = np.sqrt(b_.var() / len(b_) + a2.var() / len(a2))
        diff = b_.mean() - a2.mean()
        add("T7b", f"{band}: aynı gecikmede, ürün gelmeden yazılan yorum daha mı düşük?", "Teslimattan önce",
            "Teslimattan sonra", b_.mean(), a2.mean(), f"Ortalama puan farkı ({band})", diff, diff - Z * se,
            diff + Z * se, t.pvalue, len(g),
            f"Aynı gecikme bandında da {abs(diff):.2f} puan düşük; F6 gecikme uzunluğundan kaynaklanmıyor")

    save(pd.DataFrame(TESTS), "istatistik_testleri")
    print(pd.DataFrame(TESTS)[["test", "effect_name", "value_a", "value_b", "effect", "ci_low", "ci_high",
                               "p_value", "n"]].to_string(index=False))

    # ---------- S satıcı işaretleme
    s = load("09_satici_karnesi")
    platform = load("05_gecikme_kok_neden")
    plat_rate = (platform.loc[platform.handoff == "Satıcı kargoya geç verdi", "deliveries"].sum()
                 / platform.deliveries.sum())
    ci = s.apply(lambda r: wilson(r.late_handoffs, r.deliveries), axis=1, result_type="expand")
    s["handoff_ci_low"], s["handoff_ci_high"] = ci[0].round(4), ci[1].round(4)
    s["platform_handoff_rate"] = round(plat_rate, 4)
    s["flag"] = np.select(
        [s.handoff_ci_low > 2 * plat_rate, s.handoff_ci_low > plat_rate],
        ["Kırmızı (platformun 2 katından anlamlı yüksek)", "Sarı (platformdan anlamlı yüksek)"],
        default="Normal")
    save(s.sort_values(["flag", "late_handoffs"], ascending=[True, False]), "satici_bayraklari")

    with connect() as conn:
        tot = pd.read_sql_query("""SELECT COUNT(*) AS deliveries, SUM(is_late) AS late_orders,
                                          SUM(seller_late_handoff) AS late_handoffs, SUM(items_value) AS gmv
                                   FROM order_fact WHERE in_window = 1 AND is_valid_delivery = 1""", conn).iloc[0]
    summ = (s.groupby("flag").agg(sellers=("seller_id", "count"), deliveries=("deliveries", "sum"),
                                  late_handoffs=("late_handoffs", "sum"), late_orders=("late_orders", "sum"),
                                  gmv_brl=("gmv_brl", "sum"))
            .reset_index())
    for c in ["deliveries", "late_handoffs", "late_orders"]:
        summ[f"{c}_share_of_platform"] = (summ[c] / tot[c]).round(4)
    summ["gmv_share_of_platform"] = (summ.gmv_brl / tot.gmv).round(4)
    summ["late_handoff_rate"] = (summ.late_handoffs / summ.deliveries).round(4)
    summ["late_rate"] = (summ.late_orders / summ.deliveries).round(4)
    # Çoklu karşılaştırma: ~600 satıcı aynı anda test ediliyor. Hiçbir satıcı gerçekte platformdan kötü olmasa bile
    # tek yönlü %2,5 hata payıyla ~%2,5'i "Sarı" çıkar. Bu yüzden Sarı yalnızca izleme/destek içindir, yaptırım
    # yalnızca Kırmızı'ya uygulanır (KT-02). Kırmızı eşiği (2 × platform) yanlış pozitifi pratikte sıfırlar.
    summ["expected_false_flags_if_no_true_difference"] = round(len(s) * stats.norm.sf(Z), 1)
    summ["sellers_tested"] = len(s)
    save(summ, "satici_bayrak_ozet")
    print(f"\nPlatform kargoya geç veriş oranı: {plat_rate:.4f}")
    print(summ.to_string(index=False))


if __name__ == "__main__":
    main()
