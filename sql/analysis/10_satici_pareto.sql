-- İŞ SORUSU: Geç teslimatlar az sayıda satıcıda mı toplanıyor? Bu satıcılar hacmin ne kadarını oluşturuyor?
-- Satıcılar geç teslimat sayısına göre sıralanır; kümülatif geç teslimat ve kümülatif hacim payı hesaplanır.
-- Geç payı hacim payından çok yüksekse sorun "büyük satıcılar çok satıyor" değil, belirli satıcıların kendisidir.
WITH s AS (
    SELECT main_seller_id, COUNT(*) AS deliveries, SUM(is_late) AS late_orders
    FROM order_fact
    WHERE in_window = 1 AND is_valid_delivery = 1
    GROUP BY main_seller_id
),
r AS (
    SELECT *,
           ROW_NUMBER() OVER (ORDER BY late_orders DESC, deliveries DESC)                      AS rk,
           COUNT(*) OVER ()                                                                    AS n_sellers,
           SUM(late_orders) OVER (ORDER BY late_orders DESC, deliveries DESC ROWS UNBOUNDED PRECEDING) * 1.0
               / SUM(late_orders) OVER ()                                                      AS cum_late_share,
           SUM(deliveries) OVER (ORDER BY late_orders DESC, deliveries DESC ROWS UNBOUNDED PRECEDING) * 1.0
               / SUM(deliveries) OVER ()                                                       AS cum_volume_share
    FROM s
)
SELECT rk, n_sellers, ROUND(rk * 1.0 / n_sellers, 4) AS cum_seller_share,
       ROUND(cum_late_share, 4) AS cum_late_share, ROUND(cum_volume_share, 4) AS cum_volume_share,
       CASE WHEN rk = (SELECT MIN(rk) FROM r WHERE cum_late_share >= 0.5) THEN 'geç teslimatların %50si'
            WHEN rk = (SELECT MIN(rk) FROM r WHERE cum_late_share >= 0.8) THEN 'geç teslimatların %80i'
       END AS milestone
FROM r
WHERE rk IN (10, 25, 50, 100, 200, 500, 1000)
   OR rk = (SELECT MIN(rk) FROM r WHERE cum_late_share >= 0.5)
   OR rk = (SELECT MIN(rk) FROM r WHERE cum_late_share >= 0.8)
ORDER BY rk;
