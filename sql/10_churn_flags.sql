-- churn = no successful payment in the 90 days before 2025-07-01
-- only customers whose first success is old enough to be eligible
WITH snapshot AS (
    SELECT date('2025-07-01') AS snap
),
cust AS (
    SELECT
        t.customer_id,
        MIN(CASE WHEN t.status = 'success' THEN t.txn_date END) AS first_success,
        MAX(CASE WHEN t.status = 'success' THEN t.txn_date END) AS last_success,
        SUM(CASE WHEN t.status = 'success' THEN 1 ELSE 0 END) AS success_txns,
        SUM(CASE WHEN t.status = 'failed' THEN 1 ELSE 0 END) AS failed_txns,
        COUNT(*) AS attempts,
        ROUND(SUM(CASE WHEN t.status IN ('success', 'refunded') THEN t.net_amount_inr ELSE 0 END), 2) AS net_revenue
    FROM transactions t
    GROUP BY t.customer_id
)
SELECT
    c.customer_id,
    cu.city,
    cu.acquisition_channel,
    c.first_success,
    c.last_success,
    CAST(julianday((SELECT snap FROM snapshot)) - julianday(c.last_success) AS INT) AS days_since_last_success,
    c.success_txns,
    c.failed_txns,
    ROUND(100.0 * c.failed_txns / c.attempts, 2) AS fail_rate_pct,
    c.net_revenue,
    CASE
        WHEN c.last_success IS NULL THEN NULL
        WHEN julianday((SELECT snap FROM snapshot)) - julianday(c.first_success) < 90 THEN NULL
        WHEN julianday((SELECT snap FROM snapshot)) - julianday(c.last_success) > 90 THEN 1
        ELSE 0
    END AS churned_90d
FROM cust c
JOIN customers cu ON cu.customer_id = c.customer_id
WHERE c.success_txns > 0;
