"""
Tüm analiz hattını baştan sona çalıştırır.

  0. Veriyi indir ve bütünlüğünü doğrula (indirdiklerim/olist/, SHA-1 kontrolü)
  1. Veri kalitesi kuralları + SQLite'a yükleme + order_fact
  2. SQL analizleri (sql/analysis/*.sql → outputs/*.csv)
  3. Yorum metni temaları (+ elle etiketlenmiş holdout ile doğrulama)
  4. İstatistiksel testler ve satıcı işaretleme
  5. Kohort / elde tutma
  6. Teslim tarihi (ETA) simülasyonu
  7. Haftalık talep tahmini
  8. A/B test örneklem tasarımı
  9. Business case
 10. Grafikler
 11. Testler (pytest)

Çalıştırma:  python run_all.py            (yaklaşık 2-3 dakika)
             python run_all.py --no-tests
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for _stream in (sys.stdout, sys.stderr):  # Windows konsolunda Türkçe karakter ve simgeler bozulmasın
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass
STEPS = [
    "00_download_data.py", "01_load_and_dq.py", "02_run_sql.py", "03_yorum_temalari.py", "04_istatistik.py",
    "05_kohort.py", "06_teslim_tarihi_simulasyonu.py", "07_talep_tahmini.py", "08_ab_test_tasarimi.py",
    "09_business_case.py", "10_grafikler.py",
]


def run(cmd: list[str], label: str) -> None:
    t0 = time.time()
    print(f"\n▶ {label}", flush=True)
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    if res.returncode != 0:
        print(res.stdout[-3000:])
        print(res.stderr[-3000:])
        raise SystemExit(f"✗ {label} başarısız oldu")
    print(f"  ✓ {time.time() - t0:.1f} sn")


def main() -> None:
    t0 = time.time()
    for step in STEPS:
        run([sys.executable, str(ROOT / "scripts" / step)], step)
    if "--no-tests" not in sys.argv:
        run([sys.executable, "-m", "pytest", "-q", "tests"], "pytest")
    print(f"\nTamamlandı: {time.time() - t0:.0f} sn. Çıktılar: outputs/, charts/")


if __name__ == "__main__":
    main()
