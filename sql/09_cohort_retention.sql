-- monthly cohort retention. Cohort = month of first successful payment.
WITH first_pay AS (
    SELECT
        customer_id,
        MIN(txn_month) AS cohort_month
    FROM transactions
    WHERE status = 'success'
    GROUP BY customer_id
),
activity AS (
    SELECT DISTINCT
        t.customer_id,
        f.cohort_month,
        t.txn_month
    FROM transactions t
    JOIN first_pay f ON f.customer_id = t.customer_id
    WHERE t.status = 'success'
),
with_index AS (
    SELECT
        customer_id,
        cohort_month,
        txn_month,
        (CAST(substr(txn_month, 1, 4) AS INT) - CAST(substr(cohort_month, 1, 4) AS INT)) * 12
        + (CAST(substr(txn_month, 6, 2) AS INT) - CAST(substr(cohort_month, 6, 2) AS INT)) AS month_index
    FROM activity
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS cohort_customers
    FROM first_pay
    GROUP BY cohort_month
),
retained AS (
    SELECT
        cohort_month,
        month_index,
        COUNT(DISTINCT customer_id) AS active_customers
    FROM with_index
    GROUP BY cohort_month, month_index
)
SELECT
    r.cohort_month,
    r.month_index,
    c.cohort_customers,
    r.active_customers,
    ROUND(100.0 * r.active_customers / c.cohort_customers, 2) AS retention_pct
FROM retained r
JOIN cohort_size c ON c.cohort_month = r.cohort_month
ORDER BY r.cohort_month, r.month_index;
