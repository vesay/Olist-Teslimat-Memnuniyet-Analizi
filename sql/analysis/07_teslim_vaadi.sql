-- İŞ SORUSU: Müşteriye söz verilen teslim süresi gerçekçi mi? Siparişlerin ne kadarı çok erken geliyor
-- (fazla temkinli vaat: ödeme sayfasında rakiplerden uzun süre göstermek satış kaybettirebilir) ve
-- ne kadarı yine de geç kalıyor (memnuniyet kaybı)? Ortalama tampon büyükken geç teslimat varsa sorun
-- ortalamada değil, değişkenlikte ve vaadin koşullara uyum sağlamamasındadır.
SELECT CASE WHEN customer_state = seller_state THEN 'Aynı eyalet' ELSE 'Eyaletler arası' END AS route_type,
       COUNT(*)                                      AS deliveries,
       ROUND(AVG(promised_days), 1)                  AS avg_promised_days,
       ROUND(AVG(delivery_days), 1)                  AS avg_delivery_days,
       ROUND(AVG(promised_days - delivery_days), 1)  AS avg_buffer_days,
       ROUND(AVG(delay_days <= -7), 4)               AS share_7plus_days_early,
       ROUND(AVG(delay_days <= -14), 4)              AS share_14plus_days_early,
       ROUND(AVG(is_late), 4)                        AS late_rate
FROM order_fact
WHERE in_window = 1 AND is_valid_delivery = 1
GROUP BY route_type
UNION ALL
SELECT 'Toplam', COUNT(*), ROUND(AVG(promised_days), 1), ROUND(AVG(delivery_days), 1),
       ROUND(AVG(promised_days - delivery_days), 1), ROUND(AVG(delay_days <= -7), 4),
       ROUND(AVG(delay_days <= -14), 4), ROUND(AVG(is_late), 4)
FROM order_fact
WHERE in_window = 1 AND is_valid_delivery = 1;
