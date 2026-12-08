-- İŞ SORUSU: Kasım 2017 ve Şubat–Mart 2018'deki gecikme sıçramaları nerede ve neden oldu?
-- Dönemleri normal aylarla (2017-05 – 2017-10, 2018-04 – 2018-08) eyalet bazında karşılaştırır.
-- Satıcı tarafı (kargoya veriş) sabit kalıp kargo süresi artıyorsa sorun kargo kapasitesindedir.
WITH p AS (
    SELECT CASE WHEN purchase_month = '2017-11'                    THEN '2 Kasım 2017 (Black Friday)'
                WHEN purchase_month IN ('2017-12', '2018-01')      THEN '3 Aralık 2017 – Ocak 2018'
                WHEN purchase_month IN ('2018-02', '2018-03')      THEN '4 Şubat – Mart 2018'
                WHEN purchase_month BETWEEN '2017-05' AND '2017-10'
                  OR purchase_month BETWEEN '2018-04' AND '2018-08' THEN '1 Normal aylar'
           END AS period,
           CASE WHEN customer_state IN ('SP', 'RJ', 'MG', 'RS', 'PR', 'BA', 'SC') THEN customer_state ELSE 'Diğer' END AS state,
           is_late, seller_late_handoff, seller_handling_days, carrier_transit_days, promised_days
    FROM order_fact
    WHERE in_window = 1 AND is_valid_delivery = 1
)
SELECT period, state,
       COUNT(*)                               AS deliveries,
       ROUND(AVG(is_late), 4)                 AS late_rate,
       ROUND(AVG(seller_late_handoff), 4)     AS seller_late_handoff_rate,
       ROUND(AVG(seller_handling_days), 2)    AS avg_seller_handling_days,
       ROUND(AVG(carrier_transit_days), 2)    AS avg_carrier_transit_days,
       ROUND(AVG(promised_days), 2)           AS avg_promised_days
FROM p
WHERE period IS NOT NULL
GROUP BY period, state
UNION ALL
SELECT period, 'TOPLAM', COUNT(*), ROUND(AVG(is_late), 4), ROUND(AVG(seller_late_handoff), 4),
       ROUND(AVG(seller_handling_days), 2), ROUND(AVG(carrier_transit_days), 2), ROUND(AVG(promised_days), 2)
FROM p
WHERE period IS NOT NULL
GROUP BY period
ORDER BY 1, 3 DESC;
