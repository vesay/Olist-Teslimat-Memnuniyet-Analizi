"""
Adım 9: Business case: önerilerin yıllık etkisi (geç teslimat, kötü yorum, ölçülen puan).

İlke: Her rakamın kanıt düzeyi yazılır.
  "Ölçüldü"     → doğrudan veriden (ör. işaretli satıcıların geç veriş fazlası)
  "Simülasyon"  → geçmiş veri üzerinde politika simülasyonu (ETA)
  "Varsayım"    → davranış varsayımı; A/B testiyle doğrulanmadan kesin hedef olarak kullanılmamalı

Yıllıklaştırma: Son 12 ay (analiz penceresinin son 365 günü) hacmi baz alınır.
Senaryolar: Temkinli / Baz / İyimser, her kaldıraç için açık parametrelerle.

Neden ciro (BRL) yok? Veride, kötü deneyimin müşteriyi kaybettirdiğine dair güçlü bir parasal bağ yok:
90 günlük tekrar alım her durumda ~%1 (outputs/istatistik_testleri.csv, T4/T5). Bu yüzden etki önce operasyonel
KPI'larla (geç teslimat, kötü yorum, ortalama puan) ifade edilir. Ciroya çeviri, tekrar alım farkı üzerinden
ayrıca ve "üst sınır" olarak gösterilir. Müşteri hizmetleri maliyeti için veri yoktur (EKSİK); birim maliyet
girildiğinde hesaplanacak şekilde parametrik bırakılmıştır.

Çıktılar
  outputs/business_case.csv          kaldıraç × senaryo → yıllık önlenen geç teslimat, önlenen kötü yorum
  outputs/business_case_ozet.csv     toplamlar ve platform göstergelerine etkisi (geç oranı, kötü yorum oranı)
  outputs/business_case_parametreler.csv  tüm varsayımlar tek tabloda

Çalıştırma:  python scripts/09_business_case.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (DELAY_LABELS, connect, expected_bad_after_survey_fix, load,  # noqa: E402
                    post_survey_fix_late_bad_rate, save)

SCEN = ["Temkinli", "Baz", "İyimser"]
# 8+ gün gecikmeli siparişin anket düzeltmesi sonrası puanı bilinmiyor (bkz. L6 açıklaması); senaryo içinde tutarlı
W8 = {"Temkinli": 1.0, "Baz": 0.5, "İyimser": 0.0}
PARAMS = {
    # L1: işaretli satıcıların kargoya geç veriş fazlasının kapatılan payı
    "L1_gap_closed": {"Temkinli": 0.30, "Baz": 0.50, "İyimser": 0.75},
    # L2: ETA hibrit politika; simülasyon sonucu senaryodan bağımsız, yalnızca uygulama kapsamı değişir
    "L2_coverage": {"Temkinli": 0.70, "Baz": 1.00, "İyimser": 1.00},
    # L3: kriz/zirve dönemlerinde geç oranı fazlasının kapatılan payı (kapasite planı, ek kargo firması)
    "L3_gap_closed": {"Temkinli": 0.20, "Baz": 0.35, "İyimser": 0.50},
    # L4: parçalı gönderim bilgilendirmesi → çok kalemli siparişlerde kötü yorum oranında göreli düşüş
    "L4_rel_reduction": {"Temkinli": 0.10, "Baz": 0.20, "İyimser": 0.30},
    # L5: proaktif gecikme bildirimi → geç siparişlerde kötü yorum oranında mutlak düşüş (puan)
    "L5_abs_reduction": {"Temkinli": 0.03, "Baz": 0.06, "İyimser": 0.10},
}


def main() -> None:
    with connect() as conn:
        d = pd.read_sql_query(
            """SELECT purchase_ts, purchase_month, is_late, delay_days, seller_late_handoff, main_seller_id, n_items,
                      n_sellers, review_score, review_before_delivery, items_value
               FROM order_fact WHERE in_window = 1 AND is_valid_delivery = 1""", conn, parse_dates=["purchase_ts"])
    end = d.purchase_ts.max()
    y = d[d.purchase_ts > end - pd.Timedelta(days=365)].copy()
    full_months = d.purchase_month.nunique()
    annual_factor = len(y) / len(d)  # yıllık hacim / pencere hacmi

    rv = y[y.review_score.notna()]
    bad_late = (rv[rv.is_late == 1].review_score <= 2).mean()
    bad_ontime = (rv[rv.is_late == 0].review_score <= 2).mean()
    # Önlenen bir geç teslimatın kötü yorumu ne kadar azalttığı. ÖNEMLİ: Bugünkü fark (bad_late - bad_ontime, ~54 puan)
    # kullanılamaz, çünkü geç siparişlerin yorumlarının ~%75'i ürün gelmeden yazılıyor. Yol haritasında anket kuralı
    # (BR-04) diğer kaldıraçlardan ÖNCE devreye giriyor; bu yüzden etki, anket düzeltmesi sonrası oranla hesaplanır.
    fix = post_survey_fix_late_bad_rate(rv)
    late_lift = {"Temkinli": fix["low"] - bad_ontime, "Baz": fix["mid"] - bad_ontime, "İyimser": fix["high"] - bad_ontime}
    base = dict(deliveries=len(y), late_orders=int(y.is_late.sum()), reviews=len(rv),
                bad_reviews=int((rv.review_score <= 2).sum()), avg_review=rv.review_score.mean())

    # Satıcı işaretleri ve kargoya veriş etkisi (yıllık dönemde)
    flags = load("satici_bayraklari")
    flagged = set(flags.loc[flags.flag != "Normal", "seller_id"])
    normal_rate = flags.loc[flags.flag == "Normal", "late_handoffs"].sum() / flags.loc[flags.flag == "Normal", "deliveries"].sum()
    fy = y[y.main_seller_id.isin(flagged)]
    excess_handoffs = max(fy.seller_late_handoff.sum() - normal_rate * len(fy), 0)
    late_given_handoff = y[y.seller_late_handoff == 1].is_late.mean()
    late_given_ok = y[y.seller_late_handoff == 0].is_late.mean()

    # ETA simülasyonu (değerlendirme dönemi → yıllık)
    eta = load("eta_simulasyonu").set_index("policy")
    rec = load("eta_onerilen").recommended_policy.iloc[0]
    eta_scale = len(y) / eta.loc["Mevcut (Olist vaadi)", "orders"]

    # Kriz/zirve ayları: aylık geç oranı normal ayların medyanının 2 katını aşan aylar
    m = d.groupby("purchase_month").is_late.mean()
    normal = m.median()
    crisis_months = list(m[m > 2 * normal].index)
    yc = y[y.purchase_month.isin(crisis_months)]
    crisis_excess = max(yc.is_late.sum() - normal * len(yc), 0)

    multi = rv[rv.n_items > 1]
    late_rv = rv[rv.is_late == 1]

    rows = []
    for s in SCEN:
        # L1 Satıcı SLA programı
        conv = excess_handoffs * PARAMS["L1_gap_closed"][s]
        l1_late = conv * (late_given_handoff - late_given_ok)
        rows.append(dict(lever="L1 Satıcı kargoya teslim SLA programı (işaretli satıcılar)", scenario=s,
                         evidence="Ölçüldü (satıcı fazlası) + varsayım (kapatılan pay)",
                         late_orders_avoided=l1_late, bad_reviews_avoided=l1_late * late_lift[s]))
        # L2 Hibrit ETA
        cov = PARAMS["L2_coverage"][s]
        l2_late = -eta.loc[rec, "late_orders_change"] * eta_scale * cov
        # Diğer kaldıraçlarla aynı ölçüm düzeni: önlenen geç teslimat × anket düzeltmesi sonrası fark
        rows.append(dict(lever=f"L2 Risk bazlı teslim tarihi ({rec})", scenario=s, evidence="Simülasyon",
                         late_orders_avoided=l2_late, bad_reviews_avoided=l2_late * late_lift[s]))
        # L3 Zirve/kriz kapasite planı
        l3 = crisis_excess * PARAMS["L3_gap_closed"][s]
        rows.append(dict(lever="L3 Zirve dönemi kargo kapasite planı (Black Friday, kriz ayları)", scenario=s,
                         evidence="Ölçüldü (kriz fazlası) + varsayım (kapatılan pay)",
                         late_orders_avoided=l3, bad_reviews_avoided=l3 * late_lift[s]))
        # L4 Parçalı gönderim bilgilendirmesi
        rows.append(dict(lever="L4 Parçalı gönderim bilgilendirmesi ve paket bazlı takip", scenario=s,
                         evidence="Varsayım: A/B testi E2 ile doğrulanacak", late_orders_avoided=0.0,
                         bad_reviews_avoided=expected_bad_after_survey_fix(multi, fix, W8[s]).sum()
                         * PARAMS["L4_rel_reduction"][s]))
        # L5 Proaktif gecikme bildirimi
        rows.append(dict(lever="L5 Proaktif gecikme bildirimi", scenario=s,
                         evidence="Varsayım: A/B testi E1 ile doğrulanacak", late_orders_avoided=0.0,
                         bad_reviews_avoided=len(late_rv) * PARAMS["L5_abs_reduction"][s]))
    bc = pd.DataFrame(rows)
    # Kaldıraçlar aynı siparişleri etkileyebilir (ör. işaretli satıcının kriz ayındaki siparişi): toplamda
    # çifte sayımı önlemek için geç teslimat toplamına %15 örtüşme indirimi uygulanır.
    bc[["late_orders_avoided", "bad_reviews_avoided"]] = bc[["late_orders_avoided", "bad_reviews_avoided"]].round(0)
    save(bc, "business_case")

    # Ölçüm düzeltmesi (L6): anket teslimattan sonra gönderilirse ölçülen ortalama puan ne olur?
    # Deneyim değişmez; "ürünü almadan verilen" puanlar, AYNI GECİKME BANDINDA teslimattan sonra verilen puan düzeyine
    # taşınır. (Tek bir ortalama kullanmak yanlış olur: teslimattan sonra yazılan geç yorumların çoğu 1-3 gün gecikmeden
    # geliyor; 8+ gün gecikmeli siparişlere bu puanı vermek düzeltmeyi şişirir.) 8+ gün bandında teslimattan sonra
    # yazılmış yorum yok. Bu bilinmezlik TEK parametreyle (w8) ve kaldıraç etkisiyle TUTARLI biçimde senaryolanır:
    #   w8 = 1: 8+ gün geciken sipariş, ürün geldikten sonra 4-7 gün bandı gibi puanlanır → geç teslimatı önlemenin
    #           değeri DÜŞÜK (Temkinli kaldıraç), ölçüm düzeltmesi BÜYÜK
    #   w8 = 0: 8+ gün gecikmenin bugünkü puanı kalır → önlemenin değeri YÜKSEK (İyimser kaldıraç), düzeltme KÜÇÜK
    # (post_survey_fix_late_bad_rate: low ↔ w8=1, high ↔ w8=0, mid ↔ 0,5)
    lt = rv[(rv.is_late == 1) & rv.review_before_delivery.notna()].copy()
    lt["band"] = pd.cut(lt.delay_days, [0, 3, 7, 10_000], labels=DELAY_LABELS)
    before = lt[lt.review_before_delivery == 1]
    sc = fix["after_score"]
    fixed_avg, fixed_bad = {}, {}
    for sname, w8 in W8.items():
        b8 = before.band == "8+"
        target = before.band.map({"1-3": sc["1-3"], "4-7": sc["4-7"]}).astype(float)
        target[b8] = (1 - w8) * before.loc[b8, "review_score"] + w8 * sc["4-7"]
        fixed_avg[sname] = (rv.review_score.sum() - before.review_score.sum() + target.sum()) / len(rv)
        fixed_bad[sname] = expected_bad_after_survey_fix(rv, fix, w8).sum()


    OVERLAP = 0.15
    summ = []
    for s in SCEN:
        b = bc[bc.scenario == s]
        late_av = b.late_orders_avoided.sum() * (1 - OVERLAP)
        bad_av = b.bad_reviews_avoided.sum() * (1 - OVERLAP)
        new_late_rate = (base["late_orders"] - late_av) / base["deliveries"]
        bad_fixed = fixed_bad[s]  # anket düzeltmesi sonrası kötü yorum sayısı (deneyim aynı, ölçüm doğru)
        new_bad_rate = (bad_fixed - bad_av) / base["reviews"]
        summ.append(dict(scenario=s, late_orders_avoided=round(late_av), bad_reviews_avoided=round(bad_av),
                         late_rate_before=round(base["late_orders"] / base["deliveries"], 4),
                         late_rate_after=round(new_late_rate, 4),
                         bad_review_rate_before=round(base["bad_reviews"] / base["reviews"], 4),
                         bad_review_rate_measurement_fixed=round(bad_fixed / base["reviews"], 4),
                         bad_review_rate_after=round(new_bad_rate, 4),
                         deliveries_per_year=base["deliveries"], reviews_per_year=base["reviews"]))
    summ = pd.DataFrame(summ)
    summ["measurement_fix_reviews_affected"] = len(before)
    summ["avg_review_measured_now"] = round(base["avg_review"], 3)
    summ["avg_review_after_survey_fix"] = summ.scenario.map(fixed_avg).round(3)

    # Ciroya çeviri (üst sınır): önlenen geç teslimat → ilk siparişi geç gelen müşterinin tekrar alım açığı
    tests = load("istatistik_testleri").set_index("test")
    rep_gap = -tests.loc["T4", "effect"] / 100  # yüzde puan → oran
    aov = y.items_value.mean()
    summ["repeat_gap_pp"] = round(rep_gap * 100, 3)
    summ["revenue_upper_bound_brl"] = (summ.late_orders_avoided * rep_gap * aov).round(0)
    summ["aov_brl"] = round(aov, 2)
    save(summ, "business_case_ozet")

    params = [dict(parameter=k, scenario=s, value=v) for k, sv in PARAMS.items() for s, v in sv.items()]
    params += [dict(parameter=n, scenario="(veriden)", value=round(v, 5)) for n, v in [
        ("bad_review_rate_late", bad_late), ("bad_review_rate_on_time", bad_ontime),
        ("late_bad_rate_after_survey_fix_low", fix["low"]), ("late_bad_rate_after_survey_fix_mid", fix["mid"]),
        ("late_bad_rate_after_survey_fix_high", fix["high"]),
        ("late_lift_Temkinli", late_lift["Temkinli"]), ("late_lift_Baz", late_lift["Baz"]),
        ("late_lift_İyimser", late_lift["İyimser"]), ("late_lift_naive_current_survey", bad_late - bad_ontime),
        ("late_share_delay_1_3", fix["weights"]["1-3"]), ("late_share_delay_4_7", fix["weights"]["4-7"]),
        ("late_share_delay_8_plus", fix["weights"]["8+"]),
        ("after_delivery_reviews_1_3", fix["after_n"]["1-3"]), ("after_delivery_reviews_4_7", fix["after_n"]["4-7"]),
        ("after_delivery_reviews_8_plus", fix["after_n"]["8+"]),
        ("late_rate_if_seller_late_handoff", late_given_handoff), ("late_rate_if_seller_on_time", late_given_ok),
        ("normal_seller_late_handoff_rate", normal_rate), ("flagged_sellers", len(flagged)),
        ("excess_late_handoffs_per_year", excess_handoffs), ("crisis_months_count", len(crisis_months)),
        ("crisis_excess_late_orders_per_year", crisis_excess), ("eta_annual_scale", eta_scale),
        ("overlap_discount", OVERLAP), ("annual_factor", annual_factor), ("window_months", full_months)]]
    params.append(dict(parameter="crisis_months", scenario="(veriden)", value=", ".join(crisis_months)))
    params.append(dict(parameter="customer_service_cost_per_contact", scenario="EKSİK", value="veri yok"))
    save(pd.DataFrame(params), "business_case_parametreler")

    print(bc.pivot(index="lever", columns="scenario", values="bad_reviews_avoided")[SCEN].to_string())
    print(bc.pivot(index="lever", columns="scenario", values="late_orders_avoided")[SCEN].to_string())
    print(summ.T.to_string())
    print("Kriz ayları:", crisis_months)


if __name__ == "__main__":
    main()
