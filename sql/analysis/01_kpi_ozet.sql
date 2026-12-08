-- İŞ SORUSU: Analiz penceresinde (2017-01 – 2018-08) platformun temel göstergeleri nedir?
-- Ciro = ürün tutarı (kargo hariç). Teslimat KPI'ları yalnızca geçerli teslimatlar üzerinden.
SELECT
    COUNT(*)                                                         AS orders,
    COUNT(DISTINCT customer_unique_id)                               AS customers,
    COUNT(DISTINCT main_seller_id)                                   AS sellers,
    ROUND(SUM(items_value), 2)                                       AS gmv_brl,
    ROUND(SUM(freight_value), 2)                                     AS freight_brl,
    ROUND(AVG(items_value), 2)                                       AS aov_brl,
    ROUND(AVG(order_status = 'delivered'), 4)                        AS delivered_share,
    ROUND(AVG(order_status IN ('canceled', 'unavailable')), 4)       AS canceled_share,
    SUM(is_valid_delivery)                                           AS valid_deliveries,
    ROUND(AVG(CASE WHEN is_valid_delivery = 1 THEN is_late END), 4)  AS late_rate,
    SUM(CASE WHEN is_valid_delivery = 1 THEN is_late END)            AS late_orders,
    ROUND(AVG(CASE WHEN is_valid_delivery = 1 THEN delivery_days END), 2)  AS avg_delivery_days,
    ROUND(AVG(CASE WHEN is_valid_delivery = 1 THEN promised_days END), 2)  AS avg_promised_days,
    ROUND(AVG(review_score), 3)                                      AS avg_review,
    ROUND(AVG(review_score <= 2), 4)                                 AS bad_review_share
FROM order_fact
WHERE in_window = 1;
