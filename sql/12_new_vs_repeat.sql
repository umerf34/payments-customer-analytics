-- new vs repeat revenue. A customer is new in the month of first success.
WITH first_pay AS (
    SELECT customer_id, MIN(txn_month) AS first_month
    FROM transactions
    WHERE status = 'success'
    GROUP BY customer_id
),
monthly_cust AS (
    SELECT
        t.txn_month,
        t.customer_id,
        ROUND(SUM(t.amount_inr), 2) AS gmv_inr
    FROM transactions t
    WHERE t.status = 'success'
    GROUP BY t.txn_month, t.customer_id
)
SELECT
    m.txn_month,
    CASE WHEN m.txn_month = f.first_month THEN 'new' ELSE 'repeat' END AS customer_type,
    COUNT(*) AS customers,
    ROUND(SUM(m.gmv_inr), 2) AS gmv_inr,
    ROUND(100.0 * SUM(m.gmv_inr) / SUM(SUM(m.gmv_inr)) OVER (PARTITION BY m.txn_month), 2) AS gmv_share_pct
FROM monthly_cust m
JOIN first_pay f ON f.customer_id = m.customer_id
GROUP BY m.txn_month, customer_type
ORDER BY m.txn_month, customer_type;
