
-- Weekly night delivered orders since launch

SELECT
    DATE_TRUNC('week', created_at_ist)::DATE AS week_start,
    COUNT(*) AS night_delivered_orders,
    COUNT(DISTINCT customer_id) AS unique_night_customers,
    ROUND(SUM(gmv), 2) AS night_gmv

FROM public.orders

WHERE status = 'DELIVERED'
  AND order_hour BETWEEN 0 AND 3
  AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'

GROUP BY 1

HAVING COUNT(*) > 0

ORDER BY 1;
