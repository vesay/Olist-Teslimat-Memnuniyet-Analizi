-- İŞ SORUSU: Memnuniyet anketi ne zaman gönderiliyor? Geç siparişlerde müşteri ürünü almadan mı puan veriyor?
-- Bu, satıcı puanlarını ve platformun memnuniyet ölçümünü nasıl etkiliyor?
SELECT CASE is_late WHEN 1 THEN 'Geç teslimat' ELSE 'Zamanında teslimat' END             AS delivery,
       CASE review_before_delivery WHEN 1 THEN 'Teslimattan ÖNCE yazıldı' ELSE 'Teslimattan sonra yazıldı' END AS review_timing,
       COUNT(*)                                                                         AS reviews,
       ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY is_late), 4)             AS share_within_group,
       ROUND(AVG(review_score), 3)                                                      AS avg_review,
       ROUND(AVG(review_score <= 2), 4)                                                 AS bad_review_share,
       ROUND(AVG(julianday(date(review_created_ts)) - julianday(estimated_date)), 2)    AS avg_days_vs_promised_date,
       ROUND(AVG(julianday(date(review_created_ts)) - julianday(date(delivered_ts))), 2) AS avg_days_vs_delivery
FROM order_fact
WHERE in_window = 1 AND is_valid_delivery = 1 AND review_before_delivery IS NOT NULL
GROUP BY is_late, review_before_delivery
ORDER BY is_late DESC, review_before_delivery DESC;
