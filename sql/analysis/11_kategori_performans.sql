-- İŞ SORUSU: Ciro hangi kategorilerde yoğunlaşıyor ve bu kategorilerde teslimat/memnuniyet durumu ne?
-- (Ana kategori = siparişte en yüksek tutarlı satıcının kalemindeki kategori; ciroya göre ilk 15 kategori + Diğer)
WITH c AS (
    SELECT main_category,
           COUNT(*)                                                AS orders,
           SUM(items_value)                                        AS gmv,
           SUM(freight_value)                                      AS freight,
           SUM(CASE WHEN is_valid_delivery = 1 THEN is_late END)   AS late_orders,
           SUM(is_valid_delivery)                                  AS deliveries,
           SUM(review_score)                                       AS score_sum,
           COUNT(review_score)                                     AS reviews,
           SUM(review_score <= 2)                                  AS bad_reviews
    FROM order_fact
    WHERE in_window = 1
    GROUP BY main_category
),
r AS (SELECT *, ROW_NUMBER() OVER (ORDER BY gmv DESC) AS rk FROM c),
g AS (
    SELECT CASE WHEN rk <= 15 THEN main_category ELSE 'Diğer' END AS category, MIN(rk) AS rk,
           SUM(orders) AS orders, SUM(gmv) AS gmv, SUM(freight) AS freight, SUM(late_orders) AS late_orders,
           SUM(deliveries) AS deliveries, SUM(score_sum) AS score_sum, SUM(reviews) AS reviews,
           SUM(bad_reviews) AS bad_reviews, COUNT(*) AS n_categories
    FROM r
    GROUP BY CASE WHEN rk <= 15 THEN main_category ELSE 'Diğer' END
)
SELECT category, n_categories, orders,
       ROUND(gmv, 0)                                       AS gmv_brl,
       ROUND(gmv / SUM(gmv) OVER (), 4)                    AS gmv_share,
       ROUND(SUM(gmv) OVER (ORDER BY rk) / SUM(gmv) OVER (), 4) AS cum_gmv_share,
       ROUND(gmv / orders, 2)                              AS aov_brl,
       ROUND(freight / gmv, 3)                             AS freight_to_price,
       ROUND(late_orders * 1.0 / deliveries, 4)            AS late_rate,
       ROUND(score_sum * 1.0 / reviews, 3)                 AS avg_review,
       ROUND(bad_reviews * 1.0 / reviews, 4)               AS bad_review_share
FROM g
ORDER BY rk;
