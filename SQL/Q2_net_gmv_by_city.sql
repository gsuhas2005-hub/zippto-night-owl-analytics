
-- Q2: Net GMV by city since launch

SELECT
    city,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(
        SUM(CASE
            WHEN status = 'REFUNDED' THEN ABS(gmv)
            ELSE 0
        END), 2
    ) AS refunded_gmv,
    ROUND(SUM(gmv), 2) AS net_gmv,
    RANK() OVER (ORDER BY SUM(gmv) DESC) AS city_rank
FROM public.orders
WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY city
ORDER BY net_gmv DESC;
