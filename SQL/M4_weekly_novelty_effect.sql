
-- Weekly experiment performance
-- Includes assigned users with zero night orders

WITH assigned_users AS (
    SELECT
        customer_id,
        experiment_group
    FROM public.experiment_assignments
    WHERE assigned_at >= DATE '2026-09-28'
),

week_calendar AS (
    SELECT generate_series(
        DATE '2026-09-28',
        (
            SELECT MAX(order_date)
            FROM public.orders
        ),
        INTERVAL '1 week'
    )::DATE AS week_start
),

weekly_user_orders AS (
    SELECT
        w.week_start,
        a.customer_id,
        a.experiment_group,
        COUNT(o.order_id) AS night_orders

    FROM week_calendar w
    CROSS JOIN assigned_users a

    LEFT JOIN public.orders o
        ON o.customer_id = a.customer_id
       AND o.status = 'DELIVERED'
       AND o.order_hour BETWEEN 0 AND 3
       AND o.created_at_ist >= w.week_start
       AND o.created_at_ist < w.week_start + INTERVAL '1 week'

    GROUP BY
        w.week_start,
        a.customer_id,
        a.experiment_group
),

weekly_summary AS (
    SELECT
        week_start,
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        AVG(night_orders::NUMERIC) AS orders_per_user
    FROM weekly_user_orders
    GROUP BY week_start, experiment_group
)

SELECT
    week_start,
    experiment_group,
    assigned_users,
    total_night_orders,
    ROUND(orders_per_user, 4) AS orders_per_user

FROM weekly_summary
ORDER BY week_start, experiment_group;
