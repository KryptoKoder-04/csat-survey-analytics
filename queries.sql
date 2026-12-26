-- 1. CSAT % and Ticket Volume by Channel
SELECT
    channel_name,
    COUNT(*) AS total_tickets,
    ROUND(AVG(csat_score), 2) AS avg_csat,
    ROUND(AVG(is_satisfied) * 100, 2) AS csat_pct
FROM csat_tickets
GROUP BY channel_name
ORDER BY csat_pct DESC;

-- 2. Lowest-Scoring Sub-Categories (minimum 50 tickets)
SELECT
    category,
    sub_category,
    COUNT(*) AS total_tickets,
    ROUND(AVG(csat_score), 2) AS avg_csat,
    ROUND(AVG(is_satisfied) * 100, 2) AS csat_pct
FROM csat_tickets
GROUP BY category, sub_category
HAVING COUNT(*) >= 50
ORDER BY csat_pct ASC
LIMIT 10;

-- 3. CSAT % by Agent Tenure Bucket & Shift
SELECT
    tenure_bucket,
    agent_shift,
    COUNT(*) AS total_tickets,
    ROUND(AVG(is_satisfied) * 100, 2) AS csat_pct
FROM csat_tickets
GROUP BY tenure_bucket, agent_shift
ORDER BY tenure_bucket, csat_pct DESC;

-- 4. CSAT % by Response Time Buckets (using response_time_mins)
SELECT
    CASE
        WHEN response_time_mins <= 5 THEN '1. 0–5 mins'
        WHEN response_time_mins <= 30 THEN '2. 5–30 mins'
        WHEN response_time_mins <= 120 THEN '3. 30–120 mins'
        ELSE '4. > 120 mins'
    END AS response_bucket,
    COUNT(*) AS total_tickets,
    ROUND(AVG(is_satisfied) * 100, 2) AS csat_pct
FROM csat_tickets
GROUP BY response_bucket
ORDER BY response_bucket;

-- 5. CSAT % by Connected Handling Time (only non-null rows)
SELECT
    CASE
        WHEN connected_handling_time <= 300 THEN '1. <= 5 mins'
        WHEN connected_handling_time <= 600 THEN '2. 5–10 mins'
        ELSE '3. > 10 mins'
    END AS handling_bucket,
    COUNT(*) AS total_tickets,
    ROUND(AVG(is_satisfied) * 100, 2) AS csat_pct
FROM csat_tickets
WHERE connected_handling_time IS NOT NULL
GROUP BY handling_bucket
ORDER BY handling_bucket;

-- 6. Top 10 Complaint Cities Ranked by Ticket Volume & CSAT
SELECT
    customer_city,
    COUNT(*) AS total_tickets,
    ROUND(AVG(is_satisfied) * 100, 2) AS csat_pct,
    RANK() OVER (ORDER BY COUNT(*) DESC) AS volume_rank
FROM csat_tickets
WHERE customer_city != 'Unknown'
GROUP BY customer_city
ORDER BY volume_rank
LIMIT 10;

-- 7. Top Supervisor per Shift Ranked by CSAT %
SELECT *
FROM (
    SELECT
        agent_shift,
        supervisor,
        COUNT(*) AS total_tickets,
        ROUND(AVG(is_satisfied) * 100, 2) AS csat_pct,
        RANK() OVER (PARTITION BY agent_shift ORDER BY AVG(is_satisfied) DESC) AS shift_rank
    FROM csat_tickets
    GROUP BY agent_shift, supervisor
    HAVING COUNT(*) >= 100
)
WHERE shift_rank <= 3
ORDER BY agent_shift, shift_rank;
