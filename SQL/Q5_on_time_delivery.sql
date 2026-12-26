
-- Q5: Night vs Day On-Time Delivery Percentage

SELECT
    CASE
        WHEN order_hour BETWEEN 0 AND 3 THEN 'Night'
        ELSE 'Day'
    END AS hour_band,

    COUNT(*) AS delivered_orders,

    COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) AS on_time_orders,

    COUNT(*) FILTER (
        WHERE delivered_minutes > promised_minutes
    ) AS late_orders,

    COUNT(*) FILTER (
        WHERE delivered_minutes IS NULL
           OR promised_minutes IS NULL
    ) AS missing_delivery_metrics,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) / NULLIF(
            COUNT(*) FILTER (
                WHERE delivered_minutes IS NOT NULL
                  AND promised_minutes IS NOT NULL
            ), 0
        ),
        2
    ) AS on_time_percentage

FROM public.orders

WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
  AND status = 'DELIVERED'

GROUP BY
    CASE
        WHEN order_hour BETWEEN 0 AND 3 THEN 'Night'
        ELSE 'Day'
    END

ORDER BY hour_band;
