
-- Q12: Night orders per assigned customer
-- Free delivery vs control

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

group_metrics AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,

        ROUND(
            SUM(night_orders)::NUMERIC
            / NULLIF(COUNT(*), 0),
            4
        ) AS night_orders_per_user,

        COUNT(*) FILTER (
            WHERE night_orders > 0
        ) AS users_with_night_orders

    FROM customer_orders
    GROUP BY experiment_group
)

SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    users_with_night_orders,
    night_orders_per_user
FROM group_metrics
ORDER BY experiment_group;
