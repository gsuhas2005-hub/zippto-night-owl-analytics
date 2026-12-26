
-- Q3: Night order share since launch

SELECT
    COUNT(*) AS total_orders,

    COUNT(*) FILTER (
        WHERE order_hour >= 0 AND order_hour < 4
    ) AS night_orders,

    COUNT(*) FILTER (
        WHERE order_hour >= 4
    ) AS day_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE order_hour >= 0 AND order_hour < 4
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS night_order_share_pct

FROM public.orders
WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
  AND status = 'DELIVERED';
