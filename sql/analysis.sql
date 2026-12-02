-- Analysis queries on customer360.db (run after src/etl.py)

-- 1. Unique contacts per lifecycle stage
SELECT lifecyclestage, COUNT(*) AS contacts FROM stg_contacts GROUP BY 1 ORDER BY 2 DESC;

-- 2. Active MRR per plan
SELECT plan, ROUND(SUM(mrr_eur), 0) AS mrr FROM customer_360 WHERE contract_status = 'active' GROUP BY 1 ORDER BY 2 DESC;

-- 3. Logins per customer in the last 30 days
SELECT user_email, COUNT(*) AS logins_30d FROM stg_usage
WHERE event_type = 'login' AND DATE(event_date) > DATE('2026-11-20', '-30 day')
GROUP BY 1 ORDER BY 2 DESC LIMIT 10;

-- 4. Active contract but no product usage at all
SELECT email, company, plan, mrr_eur FROM customer_360 WHERE contract_status = 'active' AND events_90d = 0;

-- 5. MRR at risk (active customers inactive for 30+ days)
SELECT ROUND(SUM(mrr_eur), 0) AS mrr_at_risk FROM customer_360 WHERE segment = 'At risk (inactive)';

-- 6. Data quality: contracts whose e-mail does not exist in the CRM
SELECT c.contract_id, c.customer_email FROM stg_contracts c
LEFT JOIN stg_contacts p ON p.email = c.customer_email WHERE p.email IS NULL;
