-- İŞ SORUSU: Geç teslimatların kaynağı satıcı mı (ürünü kargoya son tarihten sonra verdi), kargo mu (yolda uzun kaldı)?
-- Satıcının geç teslim ettiği siparişlerde geç kalma riski ne kadar artıyor?
SELECT CASE seller_late_handoff WHEN 1 THEN 'Satıcı kargoya geç verdi' ELSE 'Satıcı zamanında verdi' END AS handoff,
       COUNT(*)                                                  AS deliveries,
       ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4)          AS delivery_share,
       SUM(is_late)                                              AS late_orders,
       ROUND(SUM(is_late) * 1.0 / SUM(SUM(is_late)) OVER (), 4)  AS share_of_all_late,
       ROUND(AVG(is_late), 4)                                    AS late_rate,
       ROUND(AVG(seller_handling_days), 2)                       AS avg_seller_handling_days,
       ROUND(AVG(carrier_transit_days), 2)                       AS avg_carrier_transit_days,
       ROUND(AVG(review_score), 3)                               AS avg_review
FROM order_fact
WHERE in_window = 1 AND is_valid_delivery = 1 AND seller_late_handoff IS NOT NULL
GROUP BY seller_late_handoff
ORDER BY seller_late_handoff;
