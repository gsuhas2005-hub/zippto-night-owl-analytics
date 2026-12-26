
-- Q8: Night customer repeat rate

WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM public.orders
    WHERE status = 'DELIVERED'
      AND order_hour BETWEEN 0 AND 3
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
    GROUP BY customer_id
)

SELECT
    COUNT(*) AS customers_with_night_orders,

    COUNT(*) FILTER (
        WHERE night_order_count >= 2
    ) AS repeat_night_customers,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_order_count >= 2
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS night_repeat_rate_pct,

    ROUND(AVG(night_order_count), 2)
        AS average_night_orders_per_customer

FROM customer_night_orders;
