SELECT
    city,
    COUNT(*) FILTER (
        WHERE status = 'DELIVERED'
    ) AS delivered_orders,

    ROUND(SUM(
        CASE WHEN status = 'DELIVERED'
        THEN gmv ELSE 0 END
    )::numeric, 2) AS delivered_gmv,

    ROUND(ABS(SUM(
        CASE WHEN status = 'REFUNDED'
        THEN gmv ELSE 0 END
    ))::numeric, 2) AS refunded_gmv,

    ROUND(SUM(gmv)::numeric, 2) AS net_gmv,

    DENSE_RANK() OVER (
        ORDER BY SUM(gmv) DESC
    ) AS city_rank

FROM public.orders

WHERE order_date >= DATE '2026-09-28'
    AND status IN ('DELIVERED', 'REFUNDED')

GROUP BY city

ORDER BY city_rank;