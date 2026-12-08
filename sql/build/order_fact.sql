-- =====================================================================
-- order_fact: Analizin tek kaynağı. Her satır bir sipariştir.
-- 01_load_and_dq.py tarafından ham tablolar yüklendikten sonra çalıştırılır.
-- Tüm KPI'lar (geç teslimat, teslim süresi, yorum puanı) burada bir kez tanımlanır.
-- =====================================================================
DROP TABLE IF EXISTS order_fact;

CREATE TABLE order_fact AS
WITH item_agg AS (
    SELECT order_id,
           COUNT(*)                     AS n_items,
           COUNT(DISTINCT seller_id)    AS n_sellers,
           SUM(price)                   AS items_value,
           SUM(freight_value)           AS freight_value,
           MAX(shipping_limit_date)     AS shipping_limit_ts
    FROM order_items
    GROUP BY order_id
),
-- Çok satıcılı siparişlerde (≈%1) "ana satıcı" = siparişte en çok tutarı olan satıcı
seller_rank AS (
    SELECT order_id, seller_id, category,
           ROW_NUMBER() OVER (PARTITION BY order_id
                              ORDER BY SUM(price) DESC, seller_id) AS rn
    FROM (SELECT oi.order_id, oi.seller_id, oi.price, p.category
          FROM order_items oi
          LEFT JOIN products p ON p.product_id = oi.product_id)
    GROUP BY order_id, seller_id
),
pay_agg AS (
    SELECT order_id, SUM(payment_value) AS payment_value,
           MAX(payment_installments) AS installments,
           MAX(CASE WHEN payment_sequential = 1 THEN payment_type END) AS payment_type
    FROM payments
    GROUP BY order_id
)
SELECT o.order_id,
       o.customer_id,
       c.customer_unique_id,
       c.customer_state,
       o.order_status,
       o.order_purchase_timestamp                       AS purchase_ts,
       substr(o.order_purchase_timestamp, 1, 7)         AS purchase_month,
       o.order_approved_at                              AS approved_ts,
       o.order_delivered_carrier_date                   AS carrier_ts,
       o.order_delivered_customer_date                  AS delivered_ts,
       o.order_estimated_delivery_date                  AS estimated_date,
       ia.n_items,
       ia.n_sellers,
       sr.seller_id                                     AS main_seller_id,
       s.seller_state,
       COALESCE(sr.category, 'unknown')                 AS main_category,
       ia.items_value,
       ia.freight_value,
       pa.payment_value,
       pa.payment_type,
       pa.installments,
       ia.shipping_limit_ts,
       -- Teslimat metrikleri (yalnızca teslim edilmiş siparişler)
       CASE WHEN o.order_delivered_customer_date IS NOT NULL
            THEN julianday(o.order_delivered_customer_date) - julianday(o.order_purchase_timestamp) END
                                                        AS delivery_days,
       julianday(o.order_estimated_delivery_date) - julianday(date(o.order_purchase_timestamp))
                                                        AS promised_days,
       CASE WHEN o.order_delivered_customer_date IS NOT NULL
            THEN julianday(date(o.order_delivered_customer_date)) - julianday(o.order_estimated_delivery_date) END
                                                        AS delay_days,   -- >0: geç, <=0: zamanında
       CASE WHEN o.order_delivered_customer_date IS NULL THEN NULL
            WHEN date(o.order_delivered_customer_date) > o.order_estimated_delivery_date THEN 1 ELSE 0 END
                                                        AS is_late,
       -- Kök neden: satıcı ürünü kargoya son teslim tarihinden sonra mı verdi?
       CASE WHEN o.order_delivered_carrier_date IS NULL THEN NULL
            WHEN o.order_delivered_carrier_date > ia.shipping_limit_ts THEN 1 ELSE 0 END
                                                        AS seller_late_handoff,
       julianday(o.order_delivered_carrier_date) - julianday(o.order_approved_at)
                                                        AS seller_handling_days,
       julianday(o.order_delivered_customer_date) - julianday(o.order_delivered_carrier_date)
                                                        AS carrier_transit_days,
       o.seq_issue,
       -- Teslimat analizlerinin ortak filtresi: teslim edildi + tarih dolu + zaman sırası tutarlı
       CASE WHEN o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
                 AND o.seq_issue = 0 THEN 1 ELSE 0 END  AS is_valid_delivery,
       r.review_score,
       r.review_creation_date                           AS review_created_ts,
       CASE WHEN r.review_creation_date IS NULL OR o.order_delivered_customer_date IS NULL THEN NULL
            WHEN date(r.review_creation_date) < date(o.order_delivered_customer_date) THEN 1 ELSE 0 END
                                                        AS review_before_delivery,
       r.review_comment_message                         AS review_comment,
       CASE WHEN date(o.order_purchase_timestamp) BETWEEN (SELECT window_start FROM analysis_window)
                                                      AND (SELECT window_end   FROM analysis_window)
            THEN 1 ELSE 0 END                           AS in_window
FROM orders o
JOIN customers c        ON c.customer_id = o.customer_id
LEFT JOIN item_agg ia   ON ia.order_id = o.order_id
LEFT JOIN seller_rank sr ON sr.order_id = o.order_id AND sr.rn = 1
LEFT JOIN sellers s     ON s.seller_id = sr.seller_id
LEFT JOIN pay_agg pa    ON pa.order_id = o.order_id
LEFT JOIN reviews r     ON r.order_id = o.order_id;

CREATE UNIQUE INDEX ix_order_fact_id ON order_fact(order_id);
CREATE INDEX ix_order_fact_cust ON order_fact(customer_unique_id);
CREATE INDEX ix_order_fact_seller ON order_fact(main_seller_id);
