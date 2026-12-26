
CREATE TABLE IF NOT EXISTS public.cost_rider_by_hour (
    hour SMALLINT PRIMARY KEY,
    rider_cost_per_order NUMERIC(10,2)
);

INSERT INTO public.cost_rider_by_hour (hour, rider_cost_per_order)
SELECT
    hour,
    CASE
        WHEN hour BETWEEN 0 AND 3 THEN 58
        WHEN hour IN (4, 5, 22, 23) THEN 42
        ELSE 34
    END
FROM generate_series(0, 23) AS hour
ON CONFLICT (hour)
DO UPDATE SET
    rider_cost_per_order = EXCLUDED.rider_cost_per_order;
	
-- Q6: Night vs Day Contribution Margin

WITH date_bounds AS (
    SELECT
        DATE '2026-09-28' AS start_date,
        MAX(order_date) AS end_date
    FROM public.orders
    WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),

calendar_nights AS (
    SELECT generate_series(
        start_date,
        end_date,
        INTERVAL '1 day'
    )::DATE AS night_date
    FROM date_bounds
),

night_store_nights AS (
    SELECT COUNT(*) AS total_store_nights
    FROM calendar_nights n
    CROSS JOIN public.stores s
    WHERE s.night_enabled = TRUE
),

night_fixed_cost AS (
    SELECT
        total_store_nights * 2300.00 AS total_night_store_cost
    FROM night_store_nights
),

base_orders AS (
    SELECT
        CASE
            WHEN o.order_hour BETWEEN 0 AND 3
                THEN 'Night'
            ELSE 'Day'
        END AS hour_band,

        o.order_id,

        (0.22 * (o.gmv - o.discount))
            + o.delivery_fee AS net_revenue,

        c.rider_cost_per_order,

        7.00 AS packaging_cost

    FROM public.orders o

    JOIN public.cost_rider_by_hour c
        ON o.order_hour = c.hour

    WHERE o.status = 'DELIVERED'
      AND o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),

margin_summary AS (
    SELECT
        hour_band,
        COUNT(*) AS delivered_orders,
        SUM(net_revenue) AS total_net_revenue,
        SUM(rider_cost_per_order) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost
    FROM base_orders
    GROUP BY hour_band
)

SELECT
    m.hour_band,
    m.delivered_orders,

    ROUND(m.total_net_revenue, 2)
        AS total_net_revenue,

    ROUND(m.total_rider_cost, 2)
        AS total_rider_cost,

    ROUND(m.total_packaging_cost, 2)
        AS total_packaging_cost,

    ROUND(
        CASE
            WHEN m.hour_band = 'Night'
                THEN f.total_night_store_cost
            ELSE 0
        END, 2
    ) AS night_store_cost,

    ROUND(
        m.total_net_revenue
        - m.total_rider_cost
        - m.total_packaging_cost
        - CASE
            WHEN m.hour_band = 'Night'
                THEN f.total_night_store_cost
            ELSE 0
          END,
        2
    ) AS total_contribution_margin,

    ROUND(
        (
            m.total_net_revenue
            - m.total_rider_cost
            - m.total_packaging_cost
            - CASE
                WHEN m.hour_band = 'Night'
                    THEN f.total_night_store_cost
                ELSE 0
              END
        ) / NULLIF(m.delivered_orders, 0),
        2
    ) AS contribution_margin_per_order

FROM margin_summary m
CROSS JOIN night_fixed_cost f
ORDER BY m.hour_band;

