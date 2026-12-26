
-- Q12: Percentage lift

WITH customer_orders AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COUNT(o.order_id) AS night_orders

    FROM public.experiment_assignments e

    LEFT JOIN public.orders o
        ON e.customer_id = o.customer_id
       AND o.status = 'DELIVERED'
       AND o.order_hour BETWEEN 0 AND 3
       AND o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'

    WHERE e.assigned_at >= DATE '2026-09-28'

    GROUP BY
        e.customer_id,
        e.experiment_group
),

rates AS (
    SELECT
        experiment_group,
        AVG(night_orders::NUMERIC) AS orders_per_user
    FROM customer_orders
    GROUP BY experiment_group
)

SELECT
    ROUND(
        MAX(orders_per_user) FILTER (
            WHERE experiment_group = 'free_delivery'
        ), 4
    ) AS free_delivery_orders_per_user,

    ROUND(
        MAX(orders_per_user) FILTER (
            WHERE experiment_group = 'control'
        ), 4
    ) AS control_orders_per_user,

    ROUND(
        100.0 * (
            MAX(orders_per_user) FILTER (
                WHERE experiment_group = 'free_delivery'
            )
            /
            NULLIF(
                MAX(orders_per_user) FILTER (
                    WHERE experiment_group = 'control'
                ), 0
            ) - 1
        ), 2
    ) AS percentage_lift

FROM rates;
