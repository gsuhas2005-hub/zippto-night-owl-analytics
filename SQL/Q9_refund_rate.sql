
-- Q9: Refund rate by night and day

WITH refund_metrics AS (
    SELECT
        CASE
            WHEN order_hour BETWEEN 0 AND 3 THEN 'Night'
            ELSE 'Day'
        END AS hour_band,

        SUM(
            CASE
                WHEN status = 'DELIVERED'
                    THEN gmv
                ELSE 0
            END
        ) AS gross_gmv,

        SUM(
            CASE
                WHEN status = 'REFUNDED'
                    THEN ABS(gmv)
                ELSE 0
            END
        ) AS refunded_gmv,

        COUNT(*) FILTER (
            WHERE status = 'DELIVERED'
        ) AS delivered_orders,

        COUNT(*) FILTER (
            WHERE status = 'REFUNDED'
        ) AS refund_rows

    FROM public.orders
    WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
      AND status IN ('DELIVERED', 'REFUNDED')

    GROUP BY
        CASE
            WHEN order_hour BETWEEN 0 AND 3 THEN 'Night'
            ELSE 'Day'
        END
)

SELECT
    hour_band,
    delivered_orders,
    refund_rows,
    ROUND(gross_gmv, 2) AS gross_gmv,
    ROUND(refunded_gmv, 2) AS refunded_gmv,

    ROUND(
        100.0 * refunded_gmv / NULLIF(gross_gmv, 0),
        2
    ) AS refund_rate_pct

FROM refund_metrics
ORDER BY hour_band;
