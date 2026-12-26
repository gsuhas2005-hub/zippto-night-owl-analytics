SELECT
    "check",
    value,
    details
FROM public.data_quality_audit
WHERE "check" ILIKE '%duplicate%';