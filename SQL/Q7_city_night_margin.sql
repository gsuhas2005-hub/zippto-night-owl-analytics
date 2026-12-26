
-- Q7: City-level night contribution margin per order

WITH date_bounds AS (
    SELECT
        DATE '2026-09-28' AS start_date,
        MAX(order_date) AS end_date
    FROM public.orders
    WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),

night_calendar AS (
    SELECT generate_series(
        start_date,
        end_date,
        INTERVAL '1 day'
    )::DATE AS night_date
    FROM date_bounds
),

city_store_cost AS (
    SELECT
        s.city,
        COUNT(*) * 2300.00 AS total_store_cost
    FROM public.stores s
    CROSS JOIN night_calendar n
    WHERE s.night_enabled = TRUE
    GROUP BY s.city
),

city_night_orders AS (
    SELECT
        o.city,
        COUNT(*) AS night_orders,
        SUM(
            (0.22 * (o.gmv - o.discount))
            + o.delivery_fee
            - c.rider_cost_per_order
            - 7.00
        ) AS margin_before_store_cost
    FROM public.orders o
    JOIN public.cost_rider_by_hour c
        ON o.order_hour = c.hour
    WHERE o.status = 'DELIVERED'
      AND o.order_hour BETWEEN 0 AND 3
      AND o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
    GROUP BY o.city
)

SELECT
    n.city,
    n.night_orders,
    ROUND(n.margin_before_store_cost, 2)
        AS margin_before_store_cost,
    ROUND(COALESCE(s.total_store_cost, 0), 2)
        AS allocated_store_cost,
    ROUND(
        (n.margin_before_store_cost
         - COALESCE(s.total_store_cost, 0))
        / NULLIF(n.night_orders, 0),
        2
    ) AS contribution_margin_per_night_order
FROM city_night_orders n
LEFT JOIN city_store_cost s
    ON n.city = s.city
ORDER BY contribution_margin_per_night_order ASC;
