"""Ortak yollar ve yardımcılar (tüm betikler kullanır)."""
import sqlite3
from decimal import ROUND_HALF_UP, Decimal
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "indirdiklerim" / "olist"
DB_PATH = ROOT / "data" / "olist.db"
SQL_DIR = ROOT / "sql"
OUT = ROOT / "outputs"
CHARTS = ROOT / "charts"

# Windows konsolunda Türkçe karakterler bozulmasın
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except Exception:
        pass


def connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise SystemExit("Veritabanı yok. Önce: python scripts/01_load_and_dq.py")
    return sqlite3.connect(DB_PATH)


def save(df: pd.DataFrame, name: str) -> Path:
    OUT.mkdir(exist_ok=True)
    path = OUT / f"{name}.csv"
    df.to_csv(path, index=False, encoding="utf-8-sig")
    return path


def load(name: str) -> pd.DataFrame:
    return pd.read_csv(OUT / f"{name}.csv", encoding="utf-8-sig")


DELAY_BANDS = [0, 3, 7, 10_000]
DELAY_LABELS = ["1-3", "4-7", "8+"]


def post_survey_fix_late_bad_rate(rv: pd.DataFrame) -> dict:
    """Anket teslimattan SONRA gönderildiğinde (BR-04) geç siparişlerde beklenen kötü yorum oranı.

    Neden gerekli? Bugün geç siparişlerin yorumlarının ~%75'i ürün gelmeden yazılıyor. Bu yorumların kötü yorum
    oranı (~%80) "ürün henüz gelmedi" durumunu ölçüyor. BR-04 devreye girdikten sonra geç siparişler ürün
    geldikten sonra puanlanacak; geç teslimatı önlemenin değeri de bu yeni ölçüm düzeninde hesaplanmalı.

    Yöntem: Geç siparişler gecikme bandına (1-3 / 4-7 / 8+ gün) ayrılır. Her bandın kötü yorum oranı yalnızca
    TESLİMATTAN SONRA yazılmış yorumlardan alınır ve bugünkü gecikme dağılımıyla ağırlıklandırılır.
    8+ gün gecikmede teslimattan sonra yazılmış yorum neredeyse yok (veri yok), bu yüzden iki sınır verilir:
      alt: 8+ gün gecikme, ürün geldikten sonra 4-7 gün bandı gibi puanlanır (iyimser)
      üst: 8+ gün gecikmenin bugünkü kötü yorum oranı aynen kalır (karamsar)
    rv: review_score dolu; is_late, delay_days, review_before_delivery sütunları olmalı.
    """
    late = rv[rv.is_late == 1].copy()
    late["band"] = pd.cut(late.delay_days, DELAY_BANDS, labels=DELAY_LABELS)
    late["bad"] = (late.review_score <= 2).astype(int)
    weights = late.band.value_counts(normalize=True).reindex(DELAY_LABELS).fillna(0)
    after = late[late.review_before_delivery == 0].groupby("band", observed=True)
    after_bad = after.bad.mean().reindex(DELAY_LABELS)
    after_score = after.review_score.mean().reindex(DELAY_LABELS)
    after_n = after.size().reindex(DELAY_LABELS).fillna(0).astype(int)
    now_bad_8 = late.loc[late.band == "8+", "bad"].mean()
    known = weights["1-3"] * after_bad["1-3"] + weights["4-7"] * after_bad["4-7"]
    low = known + weights["8+"] * after_bad["4-7"]
    high = known + weights["8+"] * now_bad_8
    return dict(low=low, high=high, mid=(low + high) / 2, weights=weights, after_bad=after_bad,
                after_score=after_score, after_n=after_n, current=late.bad.mean(), now_bad_8=now_bad_8)


def expected_bad_after_survey_fix(frame: pd.DataFrame, fix: dict, w8: float = 0.5) -> pd.Series:
    """Her yorum için anket düzeltmesi sonrası beklenen kötü yorum olasılığı (0-1).

    Ürün geldikten sonra yazılmış yorumlar aynen kalır. Geç siparişte ürün gelmeden yazılmış yorumların yerine,
    aynı gecikme bandının teslimattan sonraki kötü yorum oranı konur (8+ gün: w8 ile karışım, bkz. yukarı).
    """
    bad = (frame.review_score <= 2).astype(float)
    m = (frame.is_late == 1) & (frame.review_before_delivery == 1)
    band = pd.cut(frame.loc[m, "delay_days"], DELAY_BANDS, labels=DELAY_LABELS)
    ab = fix["after_bad"]
    target = band.map({"1-3": ab["1-3"], "4-7": ab["4-7"]}).astype(float)
    b8 = band == "8+"
    target[b8] = (1 - w8) * bad[m][b8] + w8 * ab["4-7"]
    out = bad.copy()
    out[m] = target
    return out


def tr_num(x: float, dec: int = 0) -> str:
    """1234.5 -> '1.234,5' (Türkçe biçim)."""
    q = Decimal(str(x)).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)  # yarım yukarı
    s = f"{q:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def tr_pct(x: float, dec: int = 1) -> str:
    """0.0681 -> '%6,8'."""
    return "%" + tr_num(float(Decimal(str(x)) * 100), dec)
