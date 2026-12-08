-- İŞ SORUSU: Hangi satıcılar teslimat sorununun kaynağı? (En az 30 geçerli teslimatı olan satıcılar)
-- Her satıcı için kargoya geç veriş oranı, geç teslimat oranı ve puan; çeyrek dilimlere (NTILE) ayrılır.
-- İstatistiksel işaretleme (Wilson güven aralığı ile "platform ortalamasından anlamlı kötü") 04_istatistik.py içinde.
WITH s AS (
    SELECT main_seller_id                              AS seller_id,
           MAX(seller_state)                           AS seller_state,
           COUNT(*)                                    AS deliveries,
           ROUND(SUM(items_value), 2)                  AS gmv_brl,
           SUM(seller_late_handoff)                    AS late_handoffs,
           SUM(is_late)                                AS late_orders,
           ROUND(AVG(seller_handling_days), 2)         AS avg_handling_days,
           ROUND(AVG(review_score), 3)                 AS avg_review,
           ROUND(AVG(review_score <= 2), 4)            AS bad_review_share
    FROM order_fact
    WHERE in_window = 1 AND is_valid_delivery = 1
    GROUP BY main_seller_id
    HAVING COUNT(*) >= 30
)
SELECT s.*,
       ROUND(late_handoffs * 1.0 / deliveries, 4)                        AS late_handoff_rate,
       ROUND(late_orders * 1.0 / deliveries, 4)                          AS late_rate,
       NTILE(4) OVER (ORDER BY late_handoffs * 1.0 / deliveries DESC)    AS handoff_quartile,  -- 1 = en kötü %25
       RANK()   OVER (ORDER BY late_orders DESC)                         AS late_volume_rank
FROM s
ORDER BY late_orders DESC;
