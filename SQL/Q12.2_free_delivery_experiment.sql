SELECT
    experiment_group,
    COUNT(*) AS assigned_users,
    MIN(assigned_at) AS first_assignment,
    MAX(assigned_at) AS last_assignment
FROM public.experiment_assignments
GROUP BY experiment_group
ORDER BY experiment_group;