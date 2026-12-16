
-- Furnishka CRM Lifecycle ETL
-- Reference date: 2026-11-16

-- 1. Leads in each lifecycle stage
SELECT
    lifecycle_stage,
    COUNT(*) AS total_leads
FROM leads
GROUP BY lifecycle_stage
ORDER BY total_leads DESC;


-- 2. Workload per team and priority
SELECT
    team,
    priority,
    COUNT(*) AS lead_count
FROM leads
GROUP BY team, priority
ORDER BY team, priority;


-- 3. Customer lifetime value in the renewal window
SELECT
    COUNT(DISTINCT l.lead_id) AS customers_in_renewal_window,
    SUM(o.amount) AS renewal_window_value
FROM leads l
JOIN orders o ON l.lead_id = o.lead_id
WHERE date(o.contract_end_date) >= '2026-11-16'
  AND date(o.contract_end_date) <= '2027-02-14';


-- 4. Best lead source for SQL-or-better leads
SELECT
    source,
    COUNT(*) AS total_leads,
    SUM(CASE
        WHEN lifecycle_stage IN
        ('SQL', 'Opportunity', 'Customer Onboarding',
         'Active Customer', 'Renewal', 'Service')
        THEN 1 ELSE 0
    END) AS sql_or_better,
    ROUND(
        100.0 * SUM(CASE
            WHEN lifecycle_stage IN
            ('SQL', 'Opportunity', 'Customer Onboarding',
             'Active Customer', 'Renewal', 'Service')
            THEN 1 ELSE 0
        END) / COUNT(*), 2
    ) AS conversion_percentage
FROM leads
GROUP BY source
ORDER BY conversion_percentage DESC;


-- 5. High-severity open tickets ranked by customer value
SELECT
    l.lead_id,
    l.company,
    l.email,
    t.ticket_id,
    t.severity,
    t.status,
    SUM(o.amount) AS customer_value
FROM tickets t
JOIN leads l ON l.lead_id = t.lead_id
LEFT JOIN orders o ON o.lead_id = l.lead_id
WHERE LOWER(t.severity) = 'high'
  AND LOWER(t.status) IN ('open', 'pending', 'escalated')
GROUP BY
    l.lead_id, l.company, l.email,
    t.ticket_id, t.severity, t.status
ORDER BY customer_value DESC;
