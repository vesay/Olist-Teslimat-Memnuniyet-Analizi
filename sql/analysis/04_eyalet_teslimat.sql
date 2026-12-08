-- İŞ SORUSU: Hangi eyaletlerde teslimat sorunu yoğunlaşıyor? Söz verilen süre bölgeye göre ne kadar farklı?
-- (En az 300 geçerli teslimatı olan eyaletler; geri kalanı 'Diğer' altında)
WITH s AS (
    SELECT CASE WHEN COUNT(*) OVER (PARTITION BY customer_state) >= 300 THEN customer_state ELSE 'Diğer' END AS state,
           is_late, delivery_days, promised_days, review_score, freight_value, items_value,
           CASE WHEN customer_state = seller_state THEN 1 ELSE 0 END AS same_state
    FROM order_fact
    WHERE in_window = 1 AND is_valid_delivery = 1
)
SELECT state,
       COUNT(*)                                     AS deliveries,
       ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4) AS delivery_share,
       ROUND(AVG(is_late), 4)                       AS late_rate,
       SUM(is_late)                                 AS late_orders,
       ROUND(SUM(is_late) * 1.0 / SUM(SUM(is_late)) OVER (), 4) AS late_share,
       ROUND(AVG(delivery_days), 1)                 AS avg_delivery_days,
       ROUND(AVG(promised_days), 1)                 AS avg_promised_days,
       ROUND(AVG(same_state), 3)                    AS same_state_seller_share,
       ROUND(SUM(freight_value) / SUM(items_value), 3) AS freight_to_price,
       ROUND(AVG(review_score), 3)                  AS avg_review
FROM s
GROUP BY state
ORDER BY late_orders DESC;
