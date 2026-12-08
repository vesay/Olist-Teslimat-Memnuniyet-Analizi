-- İŞ SORUSU: Müşteriler geri geliyor mu? İlk alışveriş ayına göre (kohort) sonraki aylarda tekrar alım yapanların oranı.
-- Aynı gün verilen ikinci siparişler (bölünmüş sepet) tekrar alım sayılmaz: müşteri-gün bazında tekilleştirilir.
-- Çıktı uzun formattadır (kohort × ay farkı); 05_kohort.py bunu ısı haritası tablosuna çevirir.
WITH cust_days AS (
    SELECT DISTINCT customer_unique_id, date(purchase_ts) AS d
    FROM order_fact
    WHERE in_window = 1 AND order_status NOT IN ('canceled', 'unavailable')
),
first AS (
    SELECT customer_unique_id, MIN(d) AS first_day FROM cust_days GROUP BY customer_unique_id
),
cohort_size AS (
    SELECT substr(first_day, 1, 7) AS cohort, COUNT(*) AS cohort_size FROM first GROUP BY 1
),
activity AS (
    SELECT f.customer_unique_id, substr(f.first_day, 1, 7) AS cohort,
           (CAST(substr(c.d, 1, 4) AS INT) - CAST(substr(f.first_day, 1, 4) AS INT)) * 12
         + (CAST(substr(c.d, 6, 2) AS INT) - CAST(substr(f.first_day, 6, 2) AS INT)) AS month_offset,
           c.d > f.first_day AS is_repeat_day
    FROM first f JOIN cust_days c ON c.customer_unique_id = f.customer_unique_id
)
SELECT a.cohort, a.month_offset,
       COUNT(DISTINCT a.customer_unique_id) AS active_customers,
       cs.cohort_size,
       ROUND(COUNT(DISTINCT a.customer_unique_id) * 1.0 / cs.cohort_size, 5) AS retention
FROM activity a
JOIN cohort_size cs ON cs.cohort = a.cohort
WHERE a.month_offset = 0 OR a.is_repeat_day = 1
GROUP BY a.cohort, a.month_offset
ORDER BY a.cohort, a.month_offset;
