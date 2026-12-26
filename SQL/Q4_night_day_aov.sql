
-- Q4: Night vs Day Average Order Value

SELECT
    CASE
        WHEN order_hour BETWEEN 0 AND 3 THEN 'Night'
        ELSE 'Day'
    END AS hour_band,

    COUNT(*) AS delivered_orders,

    ROUND(SUM(gmv), 2) AS total_gmv,

    ROUND(AVG(gmv), 2) AS average_order_value

FROM public.orders

WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
  AND status = 'DELIVERED'

GROUP BY
    CASE
        WHEN order_hour BETWEEN 0 AND 3 THEN 'Night'
        ELSE 'Day'
    END

ORDER BY hour_band;
