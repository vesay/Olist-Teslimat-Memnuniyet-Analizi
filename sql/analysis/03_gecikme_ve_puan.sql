-- İŞ SORUSU: Teslimat söz verilen tarihe göre ne kadar erken/geç geldiğinde müşteri puanı nasıl değişiyor?
-- Eşik nerede: 1 günlük gecikme bile zarar veriyor mu, erken teslim ek puan getiriyor mu?
WITH b AS (
    SELECT CASE WHEN delay_days <= -14 THEN 1 WHEN delay_days <= -7 THEN 2 WHEN delay_days <= -1 THEN 3
                WHEN delay_days = 0  THEN 4 WHEN delay_days <= 3  THEN 5 WHEN delay_days <= 7 THEN 6
                WHEN delay_days <= 14 THEN 7 ELSE 8 END AS bucket_order,
           review_score
    FROM order_fact
    WHERE in_window = 1 AND is_valid_delivery = 1 AND review_score IS NOT NULL
)
SELECT bucket_order,
       CASE bucket_order WHEN 1 THEN '14+ gün erken' WHEN 2 THEN '7-13 gün erken' WHEN 3 THEN '1-6 gün erken'
                         WHEN 4 THEN 'Tam gününde' WHEN 5 THEN '1-3 gün geç' WHEN 6 THEN '4-7 gün geç'
                         WHEN 7 THEN '8-14 gün geç' ELSE '15+ gün geç' END            AS delay_bucket,
       COUNT(*)                                                                 AS orders,
       ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4)                         AS order_share,
       ROUND(AVG(review_score), 3)                                              AS avg_review,
       ROUND(AVG(review_score <= 2), 4)                                         AS bad_review_share,
       ROUND(AVG(review_score = 5), 4)                                          AS five_star_share
FROM b
GROUP BY bucket_order
ORDER BY bucket_order;
