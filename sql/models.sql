-- Customer 360 data model: single customer view, segments, trigger lists, KPI view
-- Reference date: 2026-11-20 (the date of the data export)
DROP VIEW IF EXISTS customer_360;
DROP VIEW IF EXISTS trigger_renewal_60d;
DROP VIEW IF EXISTS trigger_inactive_30d;
DROP VIEW IF EXISTS kpi_segments;

CREATE VIEW customer_360 AS
WITH contract AS (            -- latest contract per customer
  SELECT * FROM (
    SELECT c.*, ROW_NUMBER() OVER (PARTITION BY customer_email ORDER BY start_date DESC) AS rn
    FROM stg_contracts c) WHERE rn = 1
), usage AS (                 -- product usage in the last 90 days
  SELECT user_email,
         COUNT(*)                       AS events_90d,
         SUM(event_type = 'login')      AS logins_90d,
         SUM(session_minutes)           AS minutes_90d,
         MAX(DATE(event_date))          AS last_active
  FROM stg_usage GROUP BY user_email
)
SELECT p.email, p.firstname, p.lastname, p.company, p.country, p.lifecyclestage, p.newsletter_optin,
       c.plan, COALESCE(c.mrr_eur, 0) AS mrr_eur, c.status AS contract_status, DATE(c.end_date) AS contract_end,
       COALESCE(u.events_90d, 0) AS events_90d, COALESCE(u.logins_90d, 0) AS logins_90d,
       COALESCE(u.minutes_90d, 0) AS minutes_90d, u.last_active,
       CAST(julianday('2026-11-20') - julianday(u.last_active) AS INT) AS days_since_active,
       CASE
         WHEN c.status = 'active' AND c.plan = 'Enterprise'                          THEN 'VIP'
         WHEN c.status = 'active' AND (u.last_active IS NULL
              OR julianday('2026-11-20') - julianday(u.last_active) > 30)           THEN 'At risk (inactive)'
         WHEN c.status = 'active'                                                    THEN 'Active customer'
         WHEN c.status IN ('expired', 'cancelled')                                   THEN 'Churned – win back'
         WHEN p.lifecyclestage IN ('marketingqualifiedlead', 'opportunity')          THEN 'Hot lead'
         ELSE 'Nurture lead'
       END AS segment
FROM stg_contacts p
LEFT JOIN contract c ON c.customer_email = p.email
LEFT JOIN usage    u ON u.user_email     = p.email;

-- Trigger 1: active contract ends within 60 days AND marketing opt-in -> renewal journey
CREATE VIEW trigger_renewal_60d AS
SELECT email, firstname, lastname, company, plan, mrr_eur, contract_end, 'renewal_60d' AS journey
FROM customer_360
WHERE contract_status = 'active'
  AND contract_end BETWEEN '2026-11-20' AND DATE('2026-11-20', '+60 day')
  AND newsletter_optin = 1;

-- Trigger 2: active customer without activity for 30+ days AND marketing opt-in -> re-activation journey
CREATE VIEW trigger_inactive_30d AS
SELECT email, firstname, lastname, company, plan, mrr_eur, days_since_active, 'reactivation' AS journey
FROM customer_360 WHERE segment = 'At risk (inactive)' AND newsletter_optin = 1;

-- KPI view for reporting
CREATE VIEW kpi_segments AS
SELECT segment, COUNT(*) AS customers, ROUND(SUM(mrr_eur), 0) AS mrr_eur,
       SUM(newsletter_optin) AS with_optin
FROM customer_360 GROUP BY segment ORDER BY customers DESC;
