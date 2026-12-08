"""
Adım 10: Rapor grafikleri (outputs/*.csv → charts/*.png).

Tasarım kuralları: tek y ekseni (çift eksen yok), ince işaretler, seçici doğrudan etiket, sönük ızgara,
renk = anlam (mavi: zamanında / mevcut / temel; turuncu: geç / sorun / öneri). Palet renk körlüğü
doğrulayıcısından geçmiştir (mavi↔turuncu CVD ΔE 24,7). Metinler seri renginde değil, metin renginde yazılır.

Çalıştırma:  python scripts/10_grafikler.py
"""
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.ticker import FuncFormatter, MultipleLocator  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CHARTS, connect, load  # noqa: E402

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
GRAY, LIGHT_GRAY = "#8f8e88", "#e4e3df"
INK, INK2, SURFACE = "#0b0b0b", "#52514e", "#fcfcfb"
SEQ = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "font.family": "DejaVu Sans", "font.size": 10.5, "text.color": INK, "axes.labelcolor": INK2,
    "axes.edgecolor": LIGHT_GRAY, "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "axes.grid": True, "grid.color": LIGHT_GRAY,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.titlesize": 13, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.titlepad": 26, "axes.grid.axis": "y", "legend.frameon": False,
})
PCT = FuncFormatter(lambda v, _: f"%{v * 100:.0f}".replace(".", ","))
PCT1 = FuncFormatter(lambda v, _: f"%{v * 100:.1f}".replace(".", ","))


def tr(v: float, dec: int = 0, pct: bool = False) -> str:
    val = Decimal(str(v)) * (100 if pct else 1)
    q = val.quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)  # yarım yukarı (çifte yuvarlama hatası yok)
    s = f"{q:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"%{s}" if pct else s


def finish(fig, name: str, subtitle: str = "", source: str = "Kaynak: Olist açık veri seti, analiz: SQL + Python"):
    if subtitle:
        fig.axes[0].text(0, 1.012, subtitle, transform=fig.axes[0].transAxes, color=INK2, fontsize=10, va="bottom")
    fig.text(0.01, 0.005, source, color=GRAY, fontsize=8, va="bottom")
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    CHARTS.mkdir(exist_ok=True)
    fig.savefig(CHARTS / f"{name}.png", dpi=160)
    plt.close(fig)
    print("  ", name)


def bars(ax, x, h, colors, width=0.62, horizontal=False):
    if horizontal:
        return ax.barh(x, h, height=width, color=colors, edgecolor=SURFACE, linewidth=2)
    return ax.bar(x, h, width=width, color=colors, edgecolor=SURFACE, linewidth=2)


# --------------------------------------------------------------------------------------------- 01
def c01_delay_vs_review():
    d = load("03_gecikme_ve_puan")
    late = d.bucket_order >= 5
    fig, ax = plt.subplots(figsize=(10, 5.2))
    b = bars(ax, d.delay_bucket, d.bad_review_share, np.where(late, ORANGE, BLUE))
    ax.yaxis.set_major_formatter(PCT)
    ax.set_ylim(0, 0.95)
    for rect, (_, r) in zip(b, d.iterrows()):
        if r.bucket_order in (3, 4, 5, 6, 8):
            ax.text(rect.get_x() + rect.get_width() / 2, r.bad_review_share + 0.02, tr(r.bad_review_share, 0, True),
                    ha="center", color=INK, fontsize=10, fontweight="bold")
    ax.axvline(3.5, color=INK2, lw=1, ls=(0, (3, 3)))
    ax.text(3.6, 0.88, "söz verilen tarih", color=INK2, fontsize=9)
    ax.set_ylabel("Kötü yorum oranı (1-2 yıldız)")
    ratio = d.loc[d.bucket_order == 5, "bad_review_share"].iloc[0] / d.loc[d.bucket_order == 4, "bad_review_share"].iloc[0]
    ax.set_title(f"Söz verilen tarihi 1-3 gün geçmek kötü yorum oranını {tr(ratio, 1)} katına çıkarıyor")
    plt.setp(ax.get_xticklabels(), fontsize=9)
    finish(fig, "01_gecikme_ve_puan", "Teslimatın söz verilen tarihe göre durumu (geçerli teslimatlar, 2017-01 – 2018-08)")


# --------------------------------------------------------------------------------------------- 02
def c02_expectation():
    d = load("beklenti_etkisi")
    d = d[(d.n_late >= 100) & (d.n_on_time >= 100)]
    x = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(10, 5.2))
    w = 0.36
    bars(ax, x - w / 2 - 0.01, d.bad_on_time, BLUE, width=w)
    bars(ax, x + w / 2 + 0.01, d.bad_late, ORANGE, width=w)
    ax.set_xticks(x, [f"{b} gün" for b in d.band])
    ax.yaxis.set_major_formatter(PCT)
    i = int(np.where(d.band == "16-20")[0][0]) if "16-20" in set(d.band) else 0
    r = d.iloc[i]
    ax.text(i - w / 2, r.bad_on_time + 0.02, tr(r.bad_on_time, 0, True), ha="center", fontsize=10, fontweight="bold")
    ax.text(i + w / 2, r.bad_late + 0.02, tr(r.bad_late, 0, True), ha="center", fontsize=10, fontweight="bold")
    ax.plot([], [], color=BLUE, lw=8, label="Söz verilen tarihte veya önce geldi")
    ax.plot([], [], color=ORANGE, lw=8, label="Söz verilen tarihten sonra geldi")
    ax.legend(loc="upper left")
    ax.set_xlabel("Gerçekleşen teslim süresi")
    ax.set_ylabel("Kötü yorum oranı")
    ax.set_title("Aynı sürede gelen sipariş: söz tutulduysa memnun, tutulmadıysa değil")
    finish(fig, "02_beklenti_etkisi", "Memnuniyeti belirleyen mutlak süre değil, verilen söz")


# --------------------------------------------------------------------------------------------- 03
def c03_monthly():
    d = load("02_aylik_trend")
    x = np.arange(len(d))
    fig, axes = plt.subplots(2, 1, figsize=(10.5, 7.4), sharex=True, gridspec_kw={"height_ratios": [1.1, 1]})
    ax = axes[0]
    crisis = d.purchase_month.isin(["2017-11", "2018-02", "2018-03"]).values
    for i in np.where(crisis)[0]:
        ax.axvspan(i - 0.5, i + 0.5, color=ORANGE, alpha=0.10, lw=0)
        axes[1].axvspan(i - 0.5, i + 0.5, color=ORANGE, alpha=0.10, lw=0)
    ax.plot(x, d.late_rate, color=ORANGE, lw=2, marker="o", ms=4.5)
    ax.yaxis.set_major_locator(MultipleLocator(0.05))
    ax.yaxis.set_major_formatter(PCT)
    ax.set_ylim(0, d.late_rate.max() * 1.18)
    ax.set_ylabel("Geç teslimat oranı")
    for m in ["2017-11", "2018-03"]:
        i = int(np.where(d.purchase_month == m)[0][0])
        ax.text(i, d.late_rate.iloc[i] + 0.012, tr(d.late_rate.iloc[i], 0, True), ha="center", fontweight="bold")
    ax.set_title("Gecikme sıçramaları kargo kaynaklı: satıcı hazırlık süresi sabit, kargoda geçen süre artıyor")
    ax2 = axes[1]
    ax2.plot(x, d.avg_carrier_transit_days, color=ORANGE, lw=2, label="Kargoda geçen süre (gün)")
    ax2.plot(x, d.avg_seller_handling_days, color=BLUE, lw=2, label="Satıcının kargoya verme süresi (gün)")
    ax2.set_ylabel("Ortalama gün")
    ax2.set_ylim(0, 15)
    ax2.text(x[-1] + 0.3, d.avg_carrier_transit_days.iloc[-1], "kargo", va="center", fontsize=9, color=INK2)
    ax2.text(x[-1] + 0.3, d.avg_seller_handling_days.iloc[-1], "satıcı", va="center", fontsize=9, color=INK2)
    ax2.legend(loc="upper left", ncol=2)
    ax2.set_xticks(x, [m[2:].replace("-", "/") for m in d.purchase_month], fontsize=8.5)
    ax2.set_xlim(-0.6, len(d) - 0.1)
    finish(fig, "03_aylik_gecikme_kaynagi", "Gölgeli aylar: Kasım 2017 (Black Friday), Şubat–Mart 2018")


# --------------------------------------------------------------------------------------------- 04
def c04_root_cause():
    d = load("05_gecikme_kok_neden").sort_values("late_rate")
    fig, ax = plt.subplots(figsize=(10.5, 3.8))
    b = bars(ax, d.handoff, d.late_rate, [BLUE, ORANGE], width=0.5, horizontal=True)
    ax.xaxis.set_major_formatter(PCT)
    ax.grid(axis="x", visible=True); ax.grid(axis="y", visible=False)
    for rect, (_, r) in zip(b, d.iterrows()):
        ax.text(r.late_rate + 0.004, rect.get_y() + rect.get_height() / 2,
                f"{tr(r.late_rate, 1, True)} geç  ·  siparişlerin {tr(r.delivery_share, 0, True)}'i  ·  "
                f"tüm gecikmelerin {tr(r.share_of_all_late, 0, True)}'i", va="center", fontsize=9.5)
    ax.set_xlim(0, 0.50)
    ax.set_xlabel("Geç teslimat oranı")
    ax.set_title("Satıcı kargoya geç verince geç teslimat riski 3,9 katına çıkıyor")
    finish(fig, "04_kok_neden_satici_kargo", "Satıcının ürünü kargoya son teslim tarihinden sonra verip vermediğine göre")


# --------------------------------------------------------------------------------------------- 05
def c05_survey():
    d = load("08_anket_zamanlamasi")
    lab = {("Geç teslimat", "Teslimattan ÖNCE yazıldı"): "Geç sipariş · ürün gelmeden yazıldı",
           ("Geç teslimat", "Teslimattan sonra yazıldı"): "Geç sipariş · ürün geldikten sonra yazıldı",
           ("Zamanında teslimat", "Teslimattan sonra yazıldı"): "Zamanında sipariş · ürün geldikten sonra"}
    d["label"] = [lab.get((a, b)) for a, b in zip(d.delivery, d.review_timing)]
    d = d.dropna(subset=["label"]).iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 3.9))
    colors = [BLUE if "Zamanında" in s else ORANGE for s in d.label]
    b = bars(ax, d.label, d.avg_review, colors, width=0.5, horizontal=True)
    for rect, (_, r) in zip(b, d.iterrows()):
        ax.text(r.avg_review + 0.05, rect.get_y() + rect.get_height() / 2,
                f"{tr(r.avg_review, 2)} puan  ·  {tr(r.reviews)} yorum", va="center", fontsize=9.5)
    ax.set_xlim(0, 6.4)
    ax.grid(axis="x", visible=True); ax.grid(axis="y", visible=False)
    ax.set_xlabel("Ortalama yorum puanı (1–5)")
    ax.set_title("Geç siparişlerde müşterilerin %74'ü ürünü almadan puan veriyor")
    finish(fig, "05_anket_zamanlamasi", "Anket teslimattan değil, söz verilen tarihten sonra gönderiliyor")


# --------------------------------------------------------------------------------------------- 06
def c06_seller_pareto():
    with connect() as conn:
        s = pd.read_sql_query("""SELECT main_seller_id, COUNT(*) n, SUM(is_late) late FROM order_fact
                                 WHERE in_window = 1 AND is_valid_delivery = 1 GROUP BY 1""", conn)
    s = s.sort_values(["late", "n"], ascending=False)
    cs = np.arange(1, len(s) + 1) / len(s)
    cl, cv = s.late.cumsum() / s.late.sum(), s.n.cumsum() / s.n.sum()
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    ax.plot(cs, cl, color=ORANGE, lw=2, label="Geç teslimatların kümülatif payı")
    ax.plot(cs, cv, color=BLUE, lw=2, label="Teslimat hacminin kümülatif payı")
    p = load("10_satici_pareto")
    r = p[p.milestone.fillna("").str.contains("50")].iloc[0]
    ax.scatter([r.cum_seller_share], [r.cum_late_share], s=60, color=ORANGE, edgecolor=SURFACE, lw=2, zorder=5)
    ax.annotate(f"Satıcıların {tr(r.cum_seller_share, 1, True)}'ü ({int(r.rk)} satıcı)\n"
                f"geç teslimatların %50'si · hacmin {tr(r.cum_volume_share, 0, True)}'i",
                (r.cum_seller_share, r.cum_late_share), xytext=(0.12, 0.42), fontsize=9.5,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.set_xlim(0, 0.6)
    ax.set_ylim(0, 1.02)
    ax.xaxis.set_major_formatter(PCT)
    ax.yaxis.set_major_formatter(PCT)
    ax.set_xlabel("Satıcılar (geç teslimat sayısına göre sıralı)")
    ax.legend(loc="lower right")
    ax.set_title("Geç teslimatlar az sayıda satıcıda toplanıyor")
    finish(fig, "06_satici_pareto", "Turuncu eğri maviden yukarıdaysa sorun hacimden değil, satıcının kendisinden")


# --------------------------------------------------------------------------------------------- 07
def c07_basket():
    d = load("12_sepet_yapisi")
    d["label"] = d.basket_type.str[2:]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    b = bars(ax, d.label, d.bad_review_share_on_time, [BLUE, ORANGE, ORANGE], width=0.5)
    for rect, (_, r) in zip(b, d.iterrows()):
        ax.text(rect.get_x() + rect.get_width() / 2, r.bad_review_share_on_time + 0.012,
                f"{tr(r.bad_review_share_on_time, 0, True)}", ha="center", fontweight="bold")
        ax.text(rect.get_x() + rect.get_width() / 2, -0.06, f"{tr(r.orders)} sipariş · {tr(r.order_share, 1, True)}",
                ha="center", fontsize=8.5, color=INK2)
    ax.yaxis.set_major_formatter(PCT)
    ax.set_ylim(0, 0.55)
    ax.set_ylabel("Kötü yorum oranı (yalnızca ZAMANINDA teslimatlar)")
    ax.set_title("Zamanında gelse bile çok satıcılı sepette her 2 müşteriden 1'i memnun değil")
    finish(fig, "07_sepet_yapisi", "Ürünler ayrı paketlerde, farklı günlerde geliyor: müşteri \"eksik geldi\" diyor")


# --------------------------------------------------------------------------------------------- 08
def c08_themes():
    d = load("yorum_temalari")
    d = d[~d.theme.str.startswith("_")]
    d = d[d.theme != "Sınıflandırılamadı"].sort_values("all_main_share")
    y = np.arange(len(d))
    h = 0.38
    fig, ax = plt.subplots(figsize=(11.5, 5.8))
    bars(ax, y + h / 2 + 0.01, d.on_time_main_share, BLUE, width=h, horizontal=True)
    bars(ax, y - h / 2 - 0.01, d.late_main_share, ORANGE, width=h, horizontal=True)
    ax.set_yticks(y, d.theme)
    ax.xaxis.set_major_formatter(PCT)
    ax.grid(axis="x", visible=True); ax.grid(axis="y", visible=False)
    for i, (_, r) in enumerate(d.iterrows()):
        for v, off in [(r.on_time_main_share, h / 2), (r.late_main_share, -h / 2)]:
            if v >= 0.10:
                ax.text(v + 0.006, i + off, tr(v, 0, True), va="center", fontsize=9)
    ax.plot([], [], color=BLUE, lw=8, label="Zamanında teslim edilen siparişler")
    ax.plot([], [], color=ORANGE, lw=8, label="Geç teslim edilen siparişler")
    ax.legend(loc="lower right")
    ax.set_xlabel("Metinli kötü yorumlar içindeki pay (ana tema)")
    ax.set_title("Zamanında siparişte bile kötü yorumun 1/3'ü: ürün eksik veya gelmedi")
    v = load("yorum_dogrulama_sonuc").iloc[0]
    finish(fig, "08_sikayet_temalari",
           f"9.127 metinli kötü yorum · kural tabanlı sınıflandırma, elle doğrulama isabeti {tr(v.precision, 0, True)}")


# --------------------------------------------------------------------------------------------- 09
def c09_eta():
    d = load("eta_simulasyonu")
    rec = load("eta_onerilen").recommended_policy.iloc[0]
    fig, ax = plt.subplots(figsize=(10, 5.6))
    groups = {"Mevcut": (d.policy.str.startswith("Mevcut"), INK), "Basit kural": (d.policy.str.startswith("Kural"), AQUA),
              "ETA modeli": (d.policy.str.startswith("Model"), BLUE), "Hibrit": (d.policy.str.startswith("Hibrit"), ORANGE)}
    for name, (mask, col) in groups.items():
        sub = d[mask]
        ax.scatter(sub.avg_promised_days, sub.late_rate, s=80 if name != "Mevcut" else 130, color=col,
                   edgecolor=SURFACE, lw=2, zorder=5, label=name, marker="D" if name == "Mevcut" else "o")
        if name == "ETA modeli":
            ax.plot(sub.avg_promised_days, sub.late_rate, color=BLUE, lw=1.2, alpha=0.6)
    offsets = {"Mevcut (Olist vaadi)": (10, -12, "left", "Mevcut Olist vaadi"),
               "Hibrit: max(mevcut, model P85)": (-8, -16, "right", "Hibrit P85 (önerilen)"),
               "Hibrit: max(mevcut, model P90)": (8, -4, "left", "Hibrit P90"),
               "Model: P95": (8, 4, "left", "Model P95"), "Model: P90": (8, 4, "left", "Model P90"),
               "Model: P80": (10, -4, "left", "Model P80"), "Kural: rota P90": (8, 6, "left", "Kural P90"),
               "Kural: rota P95": (-8, -14, "right", "Kural P95")}
    for _, r in d.iterrows():
        if r.policy in offsets:
            dx, dy, ha, label = offsets[r.policy]
            ax.annotate(label, (r.avg_promised_days, r.late_rate), xytext=(dx, dy), textcoords="offset points",
                        fontsize=8.8, color=INK2, ha=ha)
    ax.set_ylim(0.04, d.late_rate.max() * 1.1)
    ax.yaxis.set_major_formatter(PCT)
    ax.set_xlabel("Müşteriye söz verilen ortalama teslim süresi (gün)")
    ax.set_ylabel("Geç teslimat oranı")
    ax.legend(loc="upper right")
    ax.set_title("Vaadi kısaltmak geç teslimatı artırıyor; kazanç yalnızca riskli siparişte vaadi uzatmakta")
    finish(fig, "09_eta_odunlesim", f"2017-07 – 2018-08, {tr(d.orders.iloc[0])} sipariş · önerilen: {rec}")


# --------------------------------------------------------------------------------------------- 10
def c10_cohort():
    m = load("kohort_matrisi").set_index("cohort")
    cols = [f"M{i}" for i in range(1, 13)]
    v = m[cols].values.astype(float)
    fig, ax = plt.subplots(figsize=(10.5, 6.6))
    cmap = LinearSegmentedColormap.from_list("seq", SEQ)
    cmap.set_bad(SURFACE)
    im = ax.imshow(np.ma.masked_invalid(v), cmap=cmap, vmin=0, vmax=0.008, aspect="auto")
    ax.set_xticks(range(12), [c.replace("M", "") for c in cols])
    ax.set_yticks(range(len(m)), [f"{c}  (n={tr(n)})" for c, n in zip(m.index, m.cohort_size)], fontsize=8.5)
    ax.grid(False)
    for i in range(v.shape[0]):
        for j in range(v.shape[1]):
            if not np.isnan(v[i, j]) and j in (0, 2, 5):
                ax.text(j, i, f"{v[i, j] * 100:.1f}".replace(".", ","), ha="center", va="center", fontsize=7.5,
                        color="white" if v[i, j] > 0.005 else INK)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02, format=PCT1)
    cb.outline.set_visible(False)
    ax.set_xlabel("İlk alışverişten sonraki ay")
    s = load("kohort_ozet").iloc[0]
    ax.set_title(f"Müşterilerin yalnızca {tr(s.repeat_share_ever, 1, True)}'i ikinci kez alışveriş yapıyor")
    finish(fig, "10_kohort_retention", "Kohort = ilk alışveriş ayı · hücre: o ay tekrar alışveriş yapan müşteri oranı (%)")


# --------------------------------------------------------------------------------------------- 11
def c11_forecast():
    w = load("talep_haftalik")
    f = load("talep_tahmin")
    w["week"], f["week"] = pd.to_datetime(w.week), pd.to_datetime(f.week)
    fig, ax = plt.subplots(figsize=(10.5, 5))
    ax.plot(w.week, w.orders, color=BLUE, lw=2, label="Gerçekleşen haftalık sipariş")
    ax.fill_between(f.week, f.orders_low, f.orders_high, color=ORANGE, alpha=0.15, lw=0, label="Tahmin aralığı")
    ax.plot(f.week, f.orders_mid, color=ORANGE, lw=2, ls=(0, (4, 3)), label="Tahmin (orta senaryo)")
    bf17 = w.loc[w.orders.idxmax()]
    ax.annotate(f"Black Friday 2017\n{tr(bf17.orders)} sipariş", (bf17.week, bf17.orders), xytext=(15, -5),
                textcoords="offset points", fontsize=9)
    bf = f[f.is_black_friday_week].iloc[0]
    ax.annotate(f"Black Friday 2018\n~{tr(bf.orders_mid)} sipariş\n(aralık {tr(bf.orders_low)}–{tr(bf.orders_high)})",
                (bf.week, bf.orders_mid), xytext=(-140, 10), textcoords="offset points", fontsize=9,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.set_ylabel("Sipariş / hafta")
    ax.set_ylim(0, max(f.orders_high.max(), w.orders.max()) * 1.08)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: tr(v)))
    ax.legend(loc="upper left")
    ax.set_title("Kasım 2018 için kargo kapasitesi normalin ~3 katına hazırlanmalı")
    finish(fig, "11_talep_tahmini", "Haftalık seri ve 4 haftalık ortalama modeli · Black Friday katsayısı 2017'den")


# --------------------------------------------------------------------------------------------- 12
def c12_business_case():
    b = load("business_case")
    p = b.pivot(index="lever", columns="scenario", values="bad_reviews_avoided")[["Temkinli", "Baz", "İyimser"]]
    p = p.sort_values("Baz")
    ev = b.drop_duplicates("lever").set_index("lever").evidence
    labels = [f"{l.split(' ', 1)[1].split(' (')[0]}" for l in p.index]
    y = np.arange(len(p))
    fig, ax = plt.subplots(figsize=(12, 5.2))
    cols = [BLUE if ev[l].startswith(("Ölçüldü", "Simülasyon")) else ORANGE for l in p.index]
    bars(ax, y, p.Baz, cols, width=0.5, horizontal=True)
    ax.errorbar(p.Baz, y, xerr=[p.Baz - p.Temkinli, p["İyimser"] - p.Baz], fmt="none", ecolor=INK2, elinewidth=1.2,
                capsize=4)
    for i, (l, r) in enumerate(p.iterrows()):
        ax.text(r["İyimser"] + 15, i, f"{tr(r.Baz)}  ({tr(r.Temkinli)}–{tr(r['İyimser'])})", va="center", fontsize=9.5)
    ax.set_yticks(y, labels, fontsize=9.5)
    ax.grid(axis="x", visible=True); ax.grid(axis="y", visible=False)
    ax.set_xlim(0, p["İyimser"].max() * 1.35)
    ax.plot([], [], color=BLUE, lw=8, label="Veriyle ölçüldü / simülasyon")
    ax.plot([], [], color=ORANGE, lw=8, label="Varsayım: önce A/B testi")
    ax.legend(loc="lower right")
    ax.set_xlabel("Yılda önlenen kötü yorum (baz senaryo; çizgi: temkinli–iyimser)")
    s = load("business_case_ozet").set_index("scenario").loc["Baz"]
    ax.set_title(f"Yılda ~{tr(round(s.bad_reviews_avoided, -1))} kötü yorum ve "
                 f"~{tr(round(s.late_orders_avoided, -1))} geç teslimat daha az (baz senaryo)")
    finish(fig, "12_business_case", "Son 12 ay hacmiyle yıllıklaştırıldı · kötü yorum etkisi anket düzeltmesi sonrası "
                                    "ölçümle · toplamda %15 örtüşme indirimi")


def main() -> None:
    for f in [c01_delay_vs_review, c02_expectation, c03_monthly, c04_root_cause, c05_survey, c06_seller_pareto,
              c07_basket, c08_themes, c09_eta, c10_cohort, c11_forecast, c12_business_case]:
        f()


if __name__ == "__main__":
    main()
