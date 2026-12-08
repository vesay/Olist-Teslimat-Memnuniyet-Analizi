"""
Tutarlılık testleri. outputs/*.csv üretildikten sonra çalışır (python run_all.py).

  1. Veri kalitesi: bütünlük kuralları temiz, pencere doğru belirlenmiş
  2. Bulgular: ana bulgular veri yeniden işlendiğinde hâlâ geçerli mi?
  3. İzlenebilirlik: her FR bir story'ye, her story bir UAT senaryosuna bağlı mı?
  4. Dokümanlar: README, yönetici özeti ve docs/ içindeki elle yazılmış rakamlar güncel çıktılarla aynı mı?

Çalıştırma:  python -m pytest -q tests
"""
from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def res(name: str) -> pd.DataFrame:
    path = OUT / f"{name}.csv"
    if not path.exists():
        pytest.skip(f"{path.name} yok, önce: python run_all.py")
    return pd.read_csv(path, encoding="utf-8-sig")


def doc(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8").replace("**", "")


def tr_num(x: float, dec: int = 0) -> str:
    """Türkçe biçim, yarım yukarı yuvarlama (SQL'de 4 haneye yuvarlanmış değerlerde çifte yuvarlama hatasını önler)."""
    q = Decimal(str(x)).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)
    s = f"{q:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def tr_pct(x: float, dec: int = 1) -> str:
    return "%" + tr_num(float(Decimal(str(x)) * 100), dec)


def wilson_low(x: int, n: int) -> float:
    z = stats.norm.ppf(0.975)
    p = x / n
    d = 1 + z ** 2 / n
    return (p + z ** 2 / (2 * n)) / d - z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / d


# ============================================================================ 1) Veri kalitesi
def test_dq_scorecard_has_13_rules_and_integrity_is_clean():
    dq = res("dq_scorecard")
    assert list(dq.dq_rule_id) == [f"DQ-{i:02d}" for i in range(1, 14)]
    assert (dq.set_index("dq_rule_id").loc[["DQ-01", "DQ-02", "DQ-03"], "issues"] == 0).all()


def test_window_cutoff_detected_at_data_extraction_break():
    dq = res("dq_scorecard").set_index("dq_rule_id")
    assert "2018-08-22" in dq.loc["DQ-13", "rule"]
    tail = res("daily_tail_cutoff")
    after = tail[~tail.in_window]
    assert (after.ratio_to_28d_median < 0.6).all(), "kesinti sonrası günler düşük hacimli olmalı"


def test_kpi_overview_matches_window():
    k = res("01_kpi_ozet").iloc[0]
    assert k.orders == 98577
    assert 0.06 < k.late_rate < 0.075


# ============================================================================ 2) Bulgular
def test_f1_late_delivery_strongly_raises_bad_reviews():
    t = res("istatistik_testleri")
    rr = t[t.test == "T1"].iloc[0]
    assert rr.ci_low > 5
    mh = t[(t.test == "T2")]
    assert (mh.ci_low > 5).all(), "etki tabakalar içinde de korunmalı"
    lg = t[(t.test == "T3") & (t.effect_name.str.contains("lojistik"))].iloc[0]
    assert lg.ci_low > 10


def test_f1_robust_to_survey_timing():
    """T1'in bir kısmı 'ürün henüz gelmedi' etkisi; ürün geldikten sonra yazılan yorumlarda da etki anlamlı kalmalı."""
    t = res("istatistik_testleri")
    t1, t1b = t[t.test == "T1"].iloc[0], t[t.test == "T1b"].iloc[0]
    assert t1b.ci_low > 2, "ürünü alan müşteride de gecikme kötü yorumu belirgin artırmalı"
    assert t1b.effect < t1.effect / 2, "anket zamanlaması etkisi ayrıştırılmış olmalı"


def test_f6_timing_effect_holds_within_delay_band():
    t = res("istatistik_testleri")
    b = t[t.test == "T7b"]
    assert len(b) == 2 and (b.ci_high < 0).all(), "aynı gecikme bandında da ürün gelmeden yazılan yorum düşük olmalı"


def test_f2_promise_matters_more_than_absolute_time():
    b = res("beklenti_etkisi")
    sub = b[(b.n_late >= 100) & (b.n_on_time >= 100)]
    assert (sub.bad_late > 2 * sub.bad_on_time).all()


def test_f2_robust_to_survey_timing():
    """Aynı teslim süresinde, ürünü ALDIKTAN sonra puan veren müşteride de sözün tutulmaması kötü yorumu artırmalı."""
    b = res("beklenti_etkisi")
    sub = b[b.n_late_after_delivery >= 100]
    assert len(sub) >= 3 and (sub.bad_late_after_delivery > 1.5 * sub.bad_on_time).all()


def test_f4_seller_late_handoff_multiplies_late_risk():
    r = res("05_gecikme_kok_neden").set_index("handoff")
    assert r.loc["Satıcı kargoya geç verdi", "late_rate"] > 3 * r.loc["Satıcı zamanında verdi", "late_rate"]


def test_f5_flagged_sellers_concentrate_late_handoffs():
    s = res("satici_bayrak_ozet")
    flagged = s[s.flag != "Normal"]
    assert flagged.sellers.sum() == 121
    assert flagged.late_handoffs_share_of_platform.sum() > 2 * flagged.deliveries_share_of_platform.sum()


def test_f6_most_late_reviews_written_before_delivery():
    a = res("08_anket_zamanlamasi")
    late_before = a[(a.delivery == "Geç teslimat") & (a.review_timing.str.contains("ÖNCE"))].iloc[0]
    assert late_before.share_within_group > 0.6


def test_f7_no_policy_shortens_promise_without_more_late_orders():
    e = res("eta_simulasyonu")
    assert not e.shorter_and_not_later.any(), "hipotez reddedildi: kısa ve daha az geç bir politika yok"
    rec = res("eta_onerilen").recommended_policy.iloc[0]
    r = e.set_index("policy").loc[rec]
    assert r.late_orders_change < 0 and r.promised_days_change <= 1.0


def test_f8_multi_seller_baskets_unhappy_even_on_time():
    b = res("12_sepet_yapisi").set_index("basket_type")
    assert b.loc["3 Birden fazla satıcı", "bad_review_share_on_time"] > 4 * b.loc["1 Tek kalem", "bad_review_share_on_time"]


def test_f9_text_classifier_holdout_precision():
    v = res("yorum_dogrulama_sonuc").iloc[0]
    assert v.sample_size == 60
    assert v.precision >= 0.80


def test_f10_retention_gap_from_delivery_is_small():
    t = res("istatistik_testleri").set_index("test")
    assert abs(t.loc["T4", "effect"]) < 1.0  # yüzde puan
    assert res("kohort_ozet").iloc[0].repeat_share_ever < 0.05


def test_business_case_uses_post_survey_fix_world_consistently():
    p = res("business_case_parametreler").set_index("parameter")
    v = lambda k: float(p.loc[k, "value"])
    # Önlenen geç teslimatın değeri, bugünkü (ürün gelmeden yazılan yorumlarla şişmiş) farktan küçük olmalı
    assert v("late_lift_Temkinli") < v("late_lift_Baz") < v("late_lift_İyimser") < v("late_lift_naive_current_survey")
    s = res("business_case_ozet").set_index("scenario")
    # Senaryo tutarlılığı: kaldıraç değeri yüksekse ölçüm düzeltmesi küçük olmalı (aynı 8+ gün varsayımı)
    assert s.loc["Temkinli", "avg_review_after_survey_fix"] > s.loc["İyimser", "avg_review_after_survey_fix"]
    assert (s.bad_review_rate_measurement_fixed < s.bad_review_rate_before).all()
    assert (s.bad_review_rate_after < s.bad_review_rate_measurement_fixed).all()


def test_e1_powered_for_business_case_assumption():
    """E1, business case'teki L5 Baz varsayımını (6 puan) %80 güçle saptayacak şekilde planlanmalı."""
    a = res("ab_test_orneklem")
    bases = res("ab_test_tabanlar").set_index("experiment")
    e1 = bases[bases.index.str.startswith("E1")].iloc[0]
    assert e1.baseline < e1.baseline_current_survey, "E1 tabanı anket düzeltmesi sonrası olmalı (docs/07 kural 5)"
    assert ((a.experiment.str.startswith("E1")) & (a.mde_abs == 0.06)).any()


def test_ab_test_sample_sizes_are_consistent():
    a = res("ab_test_orneklem")
    # MDE büyüdükçe gereken örneklem küçülmeli
    for _, g in a.groupby("experiment"):
        assert g.sort_values("mde_abs").n_per_arm.is_monotonic_decreasing


# ============================================================================ 3) İzlenebilirlik
def test_every_fr_maps_to_a_story_and_every_story_to_uat():
    brd, us = doc("docs/04_BRD_is_gereksinimleri.md"), doc("docs/05_user_stories_ve_uat.md")
    frs = sorted(set(re.findall(r"\| (FR-\d{2}) \|", brd)))
    assert len(frs) == 22
    story_blocks = re.split(r"\n### ", us)
    covered = set()
    for block in story_blocks:
        if block.startswith("US-"):
            for a, b in re.findall(r"FR-(\d{2})(?:, FR-(\d{2}))*", block.splitlines()[0]):
                covered.add(f"FR-{a}")
            covered.update(re.findall(r"FR-\d{2}", block.splitlines()[0]))
    assert set(frs) <= covered, f"story'ye bağlanmamış FR: {set(frs) - covered}"
    stories = set(re.findall(r"### (US-\d{2})", us))
    uat_stories = set(re.findall(r"\| UAT-\d{2} \| (US-\d{2}) \|", us))
    assert stories == uat_stories, f"UAT'si olmayan story: {stories - uat_stories}"


def test_uat03_wilson_values_in_doc_are_correct():
    us = doc("docs/05_user_stories_ve_uat.md")
    assert tr_pct(wilson_low(70, 200)) in us
    assert tr_pct(wilson_low(5, 30)) in us


# ============================================================================ 4) Doküman ↔ çıktı rakamları
@pytest.fixture(scope="module")
def numbers() -> dict[str, str]:
    k = res("01_kpi_ozet").iloc[0]
    a = res("08_anket_zamanlamasi")
    late_before = a[(a.delivery == "Geç teslimat") & (a.review_timing.str.contains("ÖNCE"))].iloc[0]
    t = res("istatistik_testleri")
    bc = res("business_case_ozet").set_index("scenario").loc["Baz"]
    sb = res("12_sepet_yapisi").set_index("basket_type")
    crisis = res("06_kargo_krizi")
    ff = crisis[(crisis.period.str.startswith("4")) & (crisis.state == "TOPLAM")].iloc[0]
    rj = crisis[(crisis.period.str.startswith("4")) & (crisis.state == "RJ")].iloc[0]
    root = res("05_gecikme_kok_neden").set_index("handoff")
    bf = res("talep_tahmin").query("is_black_friday_week").iloc[0]
    v = res("yorum_dogrulama_sonuc").iloc[0]
    kh = res("kohort_ozet").iloc[0]
    ab = res("ab_test_orneklem")
    return {
        "orders": tr_num(k.orders),
        "late_rate": tr_pct(k.late_rate),
        "late_before_share": tr_pct(late_before.share_within_group),
        "late_before_score": tr_num(late_before.avg_review, 2),
        "rr": tr_num(t[t.test == "T1"].iloc[0].effect, 2),
        "mh_both": tr_num(t[t.test == "T2"].effect.min(), 2),
        "late_avoided": "~" + tr_num(round(bc.late_orders_avoided, -1)),
        "bad_avoided": "~" + tr_num(round(bc.bad_reviews_avoided, -1)),
        "late_before_after": f"{tr_pct(bc.late_rate_before)} → {tr_pct(bc.late_rate_after)}",
        "bad_before_after": (f"{tr_pct(bc.bad_review_rate_before)} → {tr_pct(bc.bad_review_rate_measurement_fixed)}"
                             f" → {tr_pct(bc.bad_review_rate_after)}"),
        "score_fix": f"{tr_num(bc.avg_review_measured_now, 2)} → {tr_num(bc.avg_review_after_survey_fix, 2)}",
        "multi_seller": tr_pct(sb.loc["3 Birden fazla satıcı", "bad_review_share_on_time"]),
        "crisis_late": tr_pct(ff.late_rate),
        "rj_late": tr_pct(rj.late_rate),
        "handoff_late": tr_pct(root.loc["Satıcı kargoya geç verdi", "late_rate"]),
        "bf_2018": "~" + tr_num(round(bf.orders_mid, -2)),
        "precision": tr_pct(v.precision),
        "repeat_ever": tr_pct(kh.repeat_share_ever),
        "e1_weeks": tr_num(ab[(ab.experiment.str.startswith("E1")) & (ab.mde_abs == 0.06)].iloc[0].weeks_needed, 1),
        "e1_base": tr_pct(res("ab_test_tabanlar").iloc[0].baseline),
        "e2_base": tr_pct(res("ab_test_tabanlar").iloc[1].baseline),
        "rr_after": tr_num(t[t.test == "T1b"].iloc[0].effect, 2),
        "sellers_tested": tr_num(res("satici_bayrak_ozet").sellers_tested.iloc[0]),
        "seller_attrib": tr_pct(root.loc["Satıcı kargoya geç verdi", "share_of_all_late"]
                                * (1 - root.loc["Satıcı zamanında verdi", "late_rate"]
                                   / root.loc["Satıcı kargoya geç verdi", "late_rate"])),
        "e2_weeks": tr_num(ab[(ab.experiment.str.startswith("E2")) & (ab.mde_abs == 0.05)].iloc[0].weeks_needed, 1),
    }


README_KEYS = ["late_rate", "late_before_share", "rr", "rr_after", "mh_both", "late_avoided", "bad_avoided",
               "multi_seller", "crisis_late", "rj_late", "handoff_late", "score_fix", "seller_attrib"]
SUMMARY_KEYS = ["orders", "rr", "rr_after", "mh_both", "bf_2018", "score_fix", "bad_avoided", "repeat_ever",
                "seller_attrib"]
FINDINGS_KEYS = ["orders", "late_before_share", "late_before_score", "rr", "rr_after", "mh_both", "multi_seller",
                 "crisis_late", "rj_late", "handoff_late", "precision", "repeat_ever", "score_fix", "sellers_tested",
                 "seller_attrib"]
CASE_KEYS = ["late_avoided", "bad_avoided", "score_fix"]
AB_KEYS = ["e1_weeks", "e2_weeks", "e1_base", "e2_base"]


@pytest.mark.parametrize("path,keys", [
    ("README.md", README_KEYS),
    ("reports/yonetici_ozeti.md", SUMMARY_KEYS),
    ("docs/03_veri_analizi_ve_bulgular.md", FINDINGS_KEYS),
    ("docs/01_proje_tanimi_ve_business_case.md", CASE_KEYS),
    ("docs/07_ab_test_plani.md", AB_KEYS),
])
def test_document_numbers_match_outputs(numbers, path, keys):
    text = doc(path)
    missing = {k: numbers[k] for k in keys if numbers[k] not in text}
    assert not missing, f"{path} içinde güncel olmayan / eksik rakam: {missing}"


def test_business_case_before_after_rates_in_docs(numbers):
    for path in ["docs/01_proje_tanimi_ve_business_case.md", "reports/yonetici_ozeti.md"]:
        text = doc(path).replace("**", "")
        for key in ["late_before_after", "bad_before_after"]:
            assert numbers[key] in text, f"{path}: {numbers[key]} bulunamadı"


def test_f1_delay_table_in_doc_is_complete():
    """F1 tablosu tüm gecikme kovalarını içermeli (eksik satır, payların toplamını yanıltıcı yapar)."""
    t = res("03_gecikme_ve_puan")
    text = doc("docs/03_veri_analizi_ve_bulgular.md")
    for _, r in t.iterrows():
        assert f"| {r.delay_bucket} | {tr_pct(r.order_share)} |" in text, f"F1 tablosunda eksik: {r.delay_bucket}"


def test_every_two_decimal_ratio_in_docs_comes_from_outputs():
    """Rakamın 'bir yerde' geçmesi yetmez: dokümanlarda 'X,XX kat' biçimindeki HER oran bir test çıktısına karşılık gelmeli.
    (Aynı rakamın iki yerde geçip yalnızca birinin bozulduğu durumu yakalar.)"""
    t = res("istatistik_testleri")
    allowed = {tr_num(v, 2) for v in pd.concat([t.effect, t.ci_low, t.ci_high]).dropna()}
    for path in ["README.md", "reports/yonetici_ozeti.md", "docs/01_proje_tanimi_ve_business_case.md",
                 "docs/03_veri_analizi_ve_bulgular.md"]:
        for num in re.findall(r"(?<![\d,])(\d+,\d{2}) kat", doc(path)):
            assert num in allowed, f"{path}: '{num} kat' hiçbir istatistik çıktısıyla eşleşmiyor"
