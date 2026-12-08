-- İŞ SORUSU: Çok kalemli / çok satıcılı siparişler daha mı sorunlu? ("Ürünlerin bir kısmı gelmedi" şikâyetleri)
-- Zamanında teslim edilen siparişlerde bile sepet yapısının kötü yorum oranına etkisi ayrıca gösterilir.
SELECT CASE WHEN n_sellers > 1 THEN '3 Birden fazla satıcı'
            WHEN n_items > 1   THEN '2 Tek satıcı, çok kalem'
            ELSE                    '1 Tek kalem' END                      AS basket_type,
       COUNT(*)                                                            AS orders,
       ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4)                    AS order_share,
       ROUND(AVG(is_late), 4)                                              AS late_rate,
       ROUND(AVG(review_score), 3)                                         AS avg_review,
       ROUND(AVG(review_score <= 2), 4)                                    AS bad_review_share,
       ROUND(AVG(CASE WHEN is_late = 0 THEN (review_score <= 2) * 1.0 END), 4) AS bad_review_share_on_time
FROM order_fact
WHERE in_window = 1 AND is_valid_delivery = 1 AND review_score IS NOT NULL
GROUP BY basket_type
ORDER BY basket_type;
