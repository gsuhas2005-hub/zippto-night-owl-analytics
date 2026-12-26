SELECT *
FROM public.data_quality_audit
ORDER BY "check";

SELECT
    COUNT(*) AS cleaned_legacy_pos_rows
FROM public.orders
WHERE source_systems ILIKE '%legacy_pos%';