-- İŞ SORUSU: Hacim, geç teslimat ve memnuniyet aylara göre nasıl değişiyor? Gecikme hangi aylarda patlıyor ve
-- bu artış satıcı tarafında mı (kargoya veriş), kargo tarafında mı (yolda geçen süre)?
SELECT
    purchase_month,
    COUNT(*)                                                                  AS orders,
    ROUND(SUM(items_value), 0)                                                AS gmv_brl,
    ROUND(AVG(CASE WHEN is_valid_delivery = 1 THEN is_late END), 4)           AS late_rate,
    ROUND(AVG(CASE WHEN is_valid_delivery = 1 THEN seller_late_handoff END), 4) AS seller_late_handoff_rate,
    ROUND(AVG(CASE WHEN is_valid_delivery = 1 THEN seller_handling_days END), 2) AS avg_seller_handling_days,
    ROUND(AVG(CASE WHEN is_valid_delivery = 1 THEN carrier_transit_days END), 2) AS avg_carrier_transit_days,
    ROUND(AVG(CASE WHEN is_valid_delivery = 1 THEN promised_days END), 2)     AS avg_promised_days,
    ROUND(AVG(CASE WHEN is_valid_delivery = 1 THEN delivery_days END), 2)     AS avg_delivery_days,
    ROUND(AVG(review_score), 3)                                               AS avg_review,
    ROUND(AVG(review_score <= 2), 4)                                          AS bad_review_share
FROM order_fact
WHERE in_window = 1
GROUP BY purchase_month
ORDER BY purchase_month;
