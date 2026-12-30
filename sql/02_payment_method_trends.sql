-- payment method mix by month, success only for GMV
WITH monthly_method AS (
    SELECT
        txn_month,
        payment_method,
        COUNT(*) AS attempts,
        SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) AS success_txns,
        ROUND(SUM(CASE WHEN status = 'success' THEN amount_inr ELSE 0 END), 2) AS gmv_inr
    FROM transactions
    GROUP BY txn_month, payment_method
),
month_totals AS (
    SELECT txn_month, SUM(success_txns) AS month_success
    FROM monthly_method
    GROUP BY txn_month
)
SELECT
    m.txn_month,
    m.payment_method,
    m.attempts,
    m.success_txns,
    m.gmv_inr,
    ROUND(100.0 * m.success_txns / t.month_success, 2) AS success_share_pct,
    ROUND(
        100.0 * m.success_txns / t.month_success
        - LAG(100.0 * m.success_txns / t.month_success) OVER (
            PARTITION BY m.payment_method ORDER BY m.txn_month
        ),
        2
    ) AS share_chg_pp
FROM monthly_method m
JOIN month_totals t ON t.txn_month = m.txn_month
ORDER BY m.txn_month, m.payment_method;
