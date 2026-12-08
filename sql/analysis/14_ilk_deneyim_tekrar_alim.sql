-- İŞ SORUSU: İlk siparişi geç gelen / kötü puan veren müşteri tekrar alışveriş yapıyor mu?
-- Gözlem penceresi: ilk siparişten sonraki 90 gün → yalnızca ilk siparişi (veri sonu − 90 gün) tarihine kadar
-- olan müşteriler alınır; böylece her müşterinin 90 günü tam gözlenir. Tekrar alım = ilk siparişten en az 1 gün sonra verilen, iptal edilmemiş sipariş.
-- Farkın istatistiksel anlamlılığı 04_istatistik.py içinde (iki oran z-testi) sınanır.
WITH o AS (
    SELECT customer_unique_id, order_id, purchase_ts, is_late, is_valid_delivery, review_score, order_status,
           ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY purchase_ts, order_id) AS rn
    FROM order_fact
    WHERE in_window = 1
),
first AS (
    SELECT * FROM o
    WHERE rn = 1 AND is_valid_delivery = 1
      AND date(purchase_ts) <= date((SELECT window_end FROM analysis_window), '-90 day')
),
rep AS (
    SELECT f.customer_unique_id,
           MAX(CASE WHEN julianday(date(x.purchase_ts)) - julianday(date(f.purchase_ts)) BETWEEN 1 AND 90
                     AND x.order_status NOT IN ('canceled', 'unavailable') THEN 1 ELSE 0 END) AS repeat_90d
    FROM first f
    LEFT JOIN o x ON x.customer_unique_id = f.customer_unique_id AND x.rn > 1
    GROUP BY f.customer_unique_id
),
j AS (
    SELECT f.is_late, f.review_score, r.repeat_90d
    FROM first f JOIN rep r ON r.customer_unique_id = f.customer_unique_id
)
SELECT 'Teslimat' AS dimension,
       CASE is_late WHEN 1 THEN 'İlk sipariş geç geldi' ELSE 'İlk sipariş zamanında geldi' END AS first_experience,
       COUNT(*) AS customers, SUM(repeat_90d) AS repeaters, ROUND(AVG(repeat_90d), 5) AS repeat_rate_90d
FROM j GROUP BY is_late
UNION ALL
SELECT 'Yorum puanı',
       CASE WHEN review_score <= 2 THEN '1-2 yıldız' WHEN review_score = 3 THEN '3 yıldız'
            WHEN review_score >= 4 THEN '4-5 yıldız' ELSE 'Yorum yok' END,
       COUNT(*), SUM(repeat_90d), ROUND(AVG(repeat_90d), 5)
FROM j GROUP BY 2
UNION ALL
SELECT 'Toplam', 'Tüm müşteriler', COUNT(*), SUM(repeat_90d), ROUND(AVG(repeat_90d), 5)
FROM j;
