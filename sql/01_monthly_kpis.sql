-- monthly volume, GMV and fail rate
WITH monthly AS (
    SELECT
        txn_month,
        COUNT(*) AS attempts,
        SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) AS success_txns,
        SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed_txns,
        SUM(CASE WHEN status = 'refunded' THEN 1 ELSE 0 END) AS refund_txns,
        ROUND(SUM(CASE WHEN status = 'success' THEN amount_inr ELSE 0 END), 2) AS gmv_inr,
        ROUND(SUM(net_amount_inr), 2) AS net_revenue_inr,
        COUNT(DISTINCT CASE WHEN status = 'success' THEN customer_id END) AS paying_customers
    FROM transactions
    GROUP BY txn_month
)
SELECT
    txn_month,
    attempts,
    success_txns,
    failed_txns,
    refund_txns,
    ROUND(100.0 * failed_txns / attempts, 2) AS fail_rate_pct,
    gmv_inr,
    net_revenue_inr,
    paying_customers,
    ROUND(gmv_inr / NULLIF(success_txns, 0), 2) AS avg_ticket_inr
FROM monthly
ORDER BY txn_month;
